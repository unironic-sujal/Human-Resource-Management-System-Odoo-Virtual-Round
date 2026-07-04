import jwt
import secrets
from functools import wraps
from datetime import datetime, timezone, timedelta
from flask import request, jsonify, g, make_response
from config import Config


def create_token(user_data):
    payload = {
        'user_id': user_data['id'],
        'employee_id': user_data['employee_id'],
        'role': user_data['role'],
        'company_id': user_data['company_id'],
        'exp': datetime.now(timezone.utc) + timedelta(hours=Config.JWT_EXPIRY_HOURS),
        'iat': datetime.now(timezone.utc)
    }
    return jwt.encode(payload, Config.JWT_SECRET, algorithm=Config.JWT_ALGORITHM)


def decode_token(token):
    try:
        payload = jwt.decode(
            token,
            Config.JWT_SECRET,
            algorithms=[Config.JWT_ALGORITHM],
            options={'require': ['exp', 'iat', 'user_id']}
        )
        return payload, None
    except jwt.ExpiredSignatureError:
        return None, 'Session expired. Please log in again.'
    except jwt.InvalidTokenError:
        return None, 'Invalid session. Please log in again.'


def get_current_user():
    return getattr(g, 'current_user', None)


def generate_csrf_token():
    return secrets.token_hex(32)


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.cookies.get('__Host-session') or request.cookies.get('session_token')
        if not token:
            if request.is_json or request.path.startswith('/api/'):
                return jsonify({'error': 'Authentication required'}), 401
            from flask import redirect, url_for
            return redirect('/login')

        payload, err = decode_token(token)
        if err:
            if request.is_json or request.path.startswith('/api/'):
                return jsonify({'error': err}), 401
            resp = make_response()
            resp.delete_cookie('session_token')
            resp.headers['Location'] = '/login'
            resp.status_code = 302
            return resp

        g.current_user = payload

        # CSRF check for state-changing requests
        if request.method in ('POST', 'PUT', 'DELETE', 'PATCH'):
            csrf_token = request.headers.get('X-CSRF-Token') or request.form.get('csrf_token')
            csrf_cookie = request.cookies.get('csrf_token')
            if not csrf_token or not csrf_cookie or csrf_token != csrf_cookie:
                return jsonify({'error': 'Invalid request token'}), 403

        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        user = get_current_user()
        if not user or user.get('role') != 'admin':
            return jsonify({'error': 'Admin access required'}), 403
        return f(*args, **kwargs)
    return decorated
