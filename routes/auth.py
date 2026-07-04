import logging
from flask import Blueprint, request, jsonify, make_response
from models.user import UserModel
from utils.validators import validate_email, validate_password, validate_name, validate_phone
from utils.password import hash_password, check_password, generate_temp_password
from utils.id_generator import generate_employee_id
from middleware.auth import create_token, login_required, admin_required, get_current_user, generate_csrf_token
from database.connection import execute_query

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')
log = logging.getLogger(__name__)


@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body is required'}), 400

    company_name = (data.get('company_name') or '').strip()
    first_name = (data.get('first_name') or '').strip()
    last_name = (data.get('last_name') or '').strip()
    email = (data.get('email') or '').strip().lower()
    phone = (data.get('phone') or '').strip()
    password = data.get('password') or ''
    confirm = data.get('confirm_password') or ''

    errors = {}

    if not company_name or len(company_name) < 2:
        errors['company_name'] = 'Company name is required (min 2 characters)'

    ok, msg = validate_name(first_name, 'First name')
    if not ok:
        errors['first_name'] = msg

    ok, msg = validate_name(last_name, 'Last name')
    if not ok:
        errors['last_name'] = msg

    ok, msg = validate_email(email)
    if not ok:
        errors['email'] = msg

    ok, msg = validate_phone(phone)
    if not ok:
        errors['phone'] = msg

    ok, msg = validate_password(password)
    if not ok:
        errors['password'] = msg

    if password != confirm:
        errors['confirm_password'] = 'Passwords do not match'

    if errors:
        return jsonify({'errors': errors}), 422

    if UserModel.find_by_email(email):
        return jsonify({'errors': {'email': 'An account with this email already exists'}}), 409

    # create company if first registration
    from config import Config
    company = execute_query(
        "SELECT id FROM companies WHERE code = %s", (Config.COMPANY_CODE,), fetch_one=True
    )
    if not company:
        company_id = execute_query(
            "INSERT INTO companies (name, code) VALUES (%s, %s)",
            (company_name, Config.COMPANY_CODE), commit=True
        )
    else:
        company_id = company['id']

    emp_id = generate_employee_id(first_name, last_name, company_id)
    pwd_hash = hash_password(password)

    user_id = UserModel.create(emp_id, email, pwd_hash, 'admin', company_id)

    execute_query(
        "INSERT INTO employee_profiles (user_id, first_name, last_name, phone, date_of_joining) "
        "VALUES (%s, %s, %s, %s, CURDATE())",
        (user_id, first_name, last_name, phone or None), commit=True
    )

    # TODO(security): implement OAuth provider support
    # TODO(security): implement MFA for admin accounts
    # TODO(security): implement leaked password detection

    log.info("New admin registered: %s", emp_id)

    return jsonify({
        'message': 'Registration successful',
        'employee_id': emp_id
    }), 201


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body is required'}), 400

    login_id = (data.get('login_id') or '').strip()
    password = data.get('password') or ''

    if not login_id or not password:
        return jsonify({'error': 'Login ID/Email and password are required'}), 400

    if '@' in login_id:
        user = UserModel.find_by_email(login_id.lower())
    else:
        user = UserModel.find_by_employee_id(login_id.upper())

    if not user or not check_password(password, user['password_hash']):
        return jsonify({'error': 'Invalid credentials'}), 401

    token = create_token(user)
    csrf = generate_csrf_token()

    resp = make_response(jsonify({
        'message': 'Login successful',
        'user': {
            'employee_id': user['employee_id'],
            'email': user['email'],
            'role': user['role'],
            'is_first_login': bool(user['is_first_login'])
        }
    }))

    resp.set_cookie(
        'session_token', token,
        httponly=True,
        samesite='Lax',
        secure=False,  # set True in production with HTTPS
        max_age=Config.JWT_EXPIRY_HOURS * 3600,
        path='/'
    )
    resp.set_cookie(
        'csrf_token', csrf,
        httponly=False,
        samesite='Lax',
        secure=False,
        max_age=Config.JWT_EXPIRY_HOURS * 3600,
        path='/'
    )

    return resp


@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    resp = make_response(jsonify({'message': 'Logged out'}))
    resp.delete_cookie('session_token', path='/')
    resp.delete_cookie('csrf_token', path='/')
    return resp


@auth_bp.route('/change-password', methods=['PUT'])
@login_required
def change_password():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body is required'}), 400

    current_pwd = data.get('current_password') or ''
    new_pwd = data.get('new_password') or ''
    confirm_pwd = data.get('confirm_password') or ''

    user = execute_query(
        "SELECT password_hash FROM users WHERE id = %s",
        (get_current_user()['user_id'],), fetch_one=True
    )

    if not check_password(current_pwd, user['password_hash']):
        return jsonify({'error': 'Current password is incorrect'}), 400

    ok, msg = validate_password(new_pwd)
    if not ok:
        return jsonify({'error': msg}), 422

    if new_pwd != confirm_pwd:
        return jsonify({'error': 'New passwords do not match'}), 422

    UserModel.update_password(get_current_user()['user_id'], hash_password(new_pwd))

    return jsonify({'message': 'Password updated successfully'})


@auth_bp.route('/me', methods=['GET'])
@login_required
def get_me():
    current = get_current_user()
    user = UserModel.find_by_id(current['user_id'])
    if not user:
        return jsonify({'error': 'User not found'}), 404

    profile = execute_query(
        "SELECT first_name, last_name, profile_picture FROM employee_profiles WHERE user_id = %s",
        (user['id'],), fetch_one=True
    )

    company = UserModel.get_company(user['company_id'])

    return jsonify({
        'user': {
            'id': user['id'],
            'employee_id': user['employee_id'],
            'email': user['email'],
            'role': user['role'],
            'is_first_login': bool(user['is_first_login']),
            'first_name': profile['first_name'] if profile else '',
            'last_name': profile['last_name'] if profile else '',
            'profile_picture': profile['profile_picture'] if profile else None,
            'company_name': company['name'] if company else '',
            'company_logo': company['logo_path'] if company else None
        }
    })
