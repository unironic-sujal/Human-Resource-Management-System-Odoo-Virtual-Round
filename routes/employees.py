import os
import uuid
import logging
from flask import Blueprint, request, jsonify
from middleware.auth import login_required, admin_required, get_current_user
from models.employee import EmployeeModel
from models.user import UserModel
from utils.validators import validate_name, validate_email, validate_phone, sanitize_string
from utils.password import hash_password, generate_temp_password
from utils.id_generator import generate_employee_id
from config import Config
from database.connection import execute_query

employees_bp = Blueprint('employees', __name__, url_prefix='/api/employees')
log = logging.getLogger(__name__)

ALLOWED_EMPLOYEE_FIELDS = {
    'phone', 'residing_address', 'personal_email', 'profile_picture',
    'about', 'love_about_job', 'interests_hobbies'
}

ADMIN_EXTRA_FIELDS = {
    'first_name', 'last_name', 'job_position', 'department', 'location',
    'manager_id', 'date_of_joining', 'date_of_birth', 'nationality',
    'gender', 'marital_status', 'bank_account_number', 'bank_name',
    'ifsc_code', 'pan_number', 'uan_number', 'emp_code'
}


@employees_bp.route('', methods=['GET'])
@login_required
def list_employees():
    user = get_current_user()
    q = request.args.get('q', '').strip()

    if q:
        employees = EmployeeModel.search(user['company_id'], q)
    else:
        employees = EmployeeModel.get_all(user['company_id'])

    result = []
    for emp in employees:
        status = EmployeeModel.get_attendance_status(emp['id'])
        result.append({
            'id': emp['id'],
            'first_name': emp['first_name'],
            'last_name': emp['last_name'],
            'login_id': emp['login_id'],
            'email': emp['email'],
            'department': emp['department'],
            'job_position': emp['job_position'],
            'profile_picture': emp['profile_picture'],
            'status': status
        })

    return jsonify({'employees': result})


@employees_bp.route('/<int:emp_id>', methods=['GET'])
@login_required
def get_employee(emp_id):
    emp = EmployeeModel.get_by_id(emp_id)
    if not emp:
        return jsonify({'error': 'Employee not found'}), 404

    user = get_current_user()
    if emp['company_id'] != user['company_id']:
        return jsonify({'error': 'Access denied'}), 403

    skills = EmployeeModel.get_skills(emp_id)
    certs = EmployeeModel.get_certifications(emp_id)
    status = EmployeeModel.get_attendance_status(emp_id)

    data = {
        'id': emp['id'],
        'user_id': emp['user_id'],
        'login_id': emp['login_id'],
        'email': emp['email'],
        'role': emp['role'],
        'first_name': emp['first_name'],
        'last_name': emp['last_name'],
        'phone': emp['phone'],
        'profile_picture': emp['profile_picture'],
        'job_position': emp['job_position'],
        'department': emp['department'],
        'location': emp['location'],
        'date_of_joining': str(emp['date_of_joining']) if emp['date_of_joining'] else None,
        'date_of_birth': str(emp['date_of_birth']) if emp['date_of_birth'] else None,
        'residing_address': emp['residing_address'],
        'nationality': emp['nationality'],
        'personal_email': emp['personal_email'],
        'gender': emp['gender'],
        'marital_status': emp['marital_status'],
        'bank_account_number': emp['bank_account_number'],
        'bank_name': emp['bank_name'],
        'ifsc_code': emp['ifsc_code'],
        'pan_number': emp['pan_number'],
        'uan_number': emp['uan_number'],
        'emp_code': emp['emp_code'],
        'about': emp['about'],
        'love_about_job': emp['love_about_job'],
        'interests_hobbies': emp['interests_hobbies'],
        'skills': [{'id': s['id'], 'name': s['skill_name']} for s in skills],
        'certifications': [{'id': c['id'], 'name': c['name'], 'issued_by': c['issued_by'],
                            'issue_date': str(c['issue_date']) if c['issue_date'] else None} for c in certs],
        'status': status
    }

    return jsonify({'employee': data})


@employees_bp.route('', methods=['POST'])
@admin_required
def create_employee():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body required'}), 400

    first_name = (data.get('first_name') or '').strip()
    last_name = (data.get('last_name') or '').strip()
    email = (data.get('email') or '').strip().lower()

    errors = {}
    ok, msg = validate_name(first_name, 'First name')
    if not ok: errors['first_name'] = msg
    ok, msg = validate_name(last_name, 'Last name')
    if not ok: errors['last_name'] = msg
    ok, msg = validate_email(email)
    if not ok: errors['email'] = msg

    if errors:
        return jsonify({'errors': errors}), 422

    if UserModel.find_by_email(email):
        return jsonify({'errors': {'email': 'Email already in use'}}), 409

    user = get_current_user()
    emp_id = generate_employee_id(first_name, last_name, user['company_id'])
    temp_pwd = generate_temp_password()
    pwd_hash = hash_password(temp_pwd)

    user_id = UserModel.create(emp_id, email, pwd_hash, 'employee', user['company_id'])

    profile_id = EmployeeModel.create(
        user_id, first_name, last_name,
        phone=data.get('phone'),
        job_position=data.get('job_position'),
        department=data.get('department'),
        location=data.get('location'),
        date_of_joining=data.get('date_of_joining'),
        manager_id=data.get('manager_id')
    )

    log.info("Employee created: %s by admin %s", emp_id, get_current_user()['employee_id'])

    return jsonify({
        'message': 'Employee created successfully',
        'employee_id': emp_id,
        'temp_password': temp_pwd,
        'profile_id': profile_id
    }), 201


@employees_bp.route('/<int:emp_id>', methods=['PUT'])
@login_required
def update_employee(emp_id):
    emp = EmployeeModel.get_by_id(emp_id)
    if not emp:
        return jsonify({'error': 'Employee not found'}), 404

    user = get_current_user()
    is_own = emp['user_id'] == user['user_id']
    is_admin = user['role'] == 'admin'

    if not is_own and not is_admin:
        return jsonify({'error': 'Access denied'}), 403

    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400

    allowed = set(ALLOWED_EMPLOYEE_FIELDS)
    if is_admin:
        allowed = allowed | ADMIN_EXTRA_FIELDS

    updates = {}
    for key, val in data.items():
        if key in allowed:
            updates[key] = sanitize_string(val) if isinstance(val, str) else val

    if not updates:
        return jsonify({'error': 'No valid fields to update'}), 400

    EmployeeModel.update(emp_id, updates)
    return jsonify({'message': 'Profile updated'})


@employees_bp.route('/<int:emp_id>', methods=['DELETE'])
@admin_required
def delete_employee(emp_id):
    emp = EmployeeModel.get_by_id(emp_id)
    if not emp:
        return jsonify({'error': 'Employee not found'}), 404

    user = get_current_user()
    if emp['user_id'] == user['user_id']:
        return jsonify({'error': 'Cannot delete your own account'}), 400

    EmployeeModel.delete(emp_id)
    return jsonify({'message': 'Employee removed'})


@employees_bp.route('/<int:emp_id>/skills', methods=['POST'])
@login_required
def add_skill(emp_id):
    emp = EmployeeModel.get_by_id(emp_id)
    if not emp:
        return jsonify({'error': 'Employee not found'}), 404

    user = get_current_user()
    if emp['user_id'] != user['user_id'] and user['role'] != 'admin':
        return jsonify({'error': 'Access denied'}), 403

    data = request.get_json()
    name = sanitize_string(data.get('skill_name', ''), 100)
    if not name:
        return jsonify({'error': 'Skill name is required'}), 400

    skill_id = EmployeeModel.add_skill(emp_id, name)
    return jsonify({'id': skill_id, 'name': name}), 201


@employees_bp.route('/<int:emp_id>/skills/<int:skill_id>', methods=['DELETE'])
@login_required
def remove_skill(emp_id, skill_id):
    emp = EmployeeModel.get_by_id(emp_id)
    if not emp:
        return jsonify({'error': 'Employee not found'}), 404
    user = get_current_user()
    if emp['user_id'] != user['user_id'] and user['role'] != 'admin':
        return jsonify({'error': 'Access denied'}), 403

    EmployeeModel.remove_skill(skill_id, emp_id)
    return jsonify({'message': 'Skill removed'})


@employees_bp.route('/<int:emp_id>/certifications', methods=['POST'])
@login_required
def add_cert(emp_id):
    emp = EmployeeModel.get_by_id(emp_id)
    if not emp:
        return jsonify({'error': 'Employee not found'}), 404
    user = get_current_user()
    if emp['user_id'] != user['user_id'] and user['role'] != 'admin':
        return jsonify({'error': 'Access denied'}), 403

    data = request.get_json()
    name = sanitize_string(data.get('name', ''), 200)
    if not name:
        return jsonify({'error': 'Certification name is required'}), 400

    cert_id = EmployeeModel.add_certification(
        emp_id, name, data.get('issued_by'), data.get('issue_date')
    )
    return jsonify({'id': cert_id, 'name': name}), 201


@employees_bp.route('/<int:emp_id>/certifications/<int:cert_id>', methods=['DELETE'])
@login_required
def remove_cert(emp_id, cert_id):
    emp = EmployeeModel.get_by_id(emp_id)
    if not emp:
        return jsonify({'error': 'Employee not found'}), 404
    user = get_current_user()
    if emp['user_id'] != user['user_id'] and user['role'] != 'admin':
        return jsonify({'error': 'Access denied'}), 403

    EmployeeModel.remove_certification(cert_id, emp_id)
    return jsonify({'message': 'Certification removed'})


@employees_bp.route('/<int:emp_id>/avatar', methods=['POST'])
@login_required
def upload_avatar(emp_id):
    emp = EmployeeModel.get_by_id(emp_id)
    if not emp:
        return jsonify({'error': 'Employee not found'}), 404

    user = get_current_user()
    if emp['user_id'] != user['user_id'] and user['role'] != 'admin':
        return jsonify({'error': 'Access denied'}), 403

    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['file']
    if not file.filename:
        return jsonify({'error': 'Empty filename'}), 400

    ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else ''
    if ext not in Config.ALLOWED_IMAGE_TYPES:
        return jsonify({'error': 'Only PNG, JPG, JPEG, WEBP allowed'}), 400

    # TODO(security): validate file content via magic bytes
    # TODO(security): scan for malware before storing

    filename = f"{uuid.uuid4().hex}.{ext}"
    filepath = os.path.join(Config.UPLOAD_FOLDER, 'avatars', filename)
    file.save(filepath)

    if emp['profile_picture']:
        old = os.path.join(Config.UPLOAD_FOLDER, 'avatars', emp['profile_picture'])
        if os.path.exists(old):
            os.remove(old)

    EmployeeModel.update(emp_id, {'profile_picture': filename})
    return jsonify({'filename': filename, 'message': 'Avatar updated'})
