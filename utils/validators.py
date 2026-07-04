import re

EMAIL_REGEX = re.compile(
    r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
)

PHONE_REGEX = re.compile(r'^\+?[1-9]\d{6,14}$')


def validate_email(email):
    if not email or not isinstance(email, str):
        return False, 'Email is required'
    email = email.strip()
    if len(email) > 150:
        return False, 'Email must be under 150 characters'
    if not EMAIL_REGEX.match(email):
        return False, 'Please enter a valid email address'
    return True, None


def validate_password(password):
    if not password:
        return False, 'Password is required'
    if len(password) < 8:
        return False, 'Password must be at least 8 characters'
    if len(password) > 128:
        return False, 'Password must be under 128 characters'
    has_upper = any(c.isupper() for c in password)
    has_lower = any(c.islower() for c in password)
    has_digit = any(c.isdigit() for c in password)
    has_special = any(c in '!@#$%^&*()_+-=[]{}|;:,.<>?' for c in password)
    if not (has_upper and has_lower and has_digit and has_special):
        return False, 'Password must include uppercase, lowercase, digit, and special character'
    return True, None


def validate_phone(phone):
    if not phone:
        return True, None  # phone is optional
    phone = phone.strip().replace(' ', '').replace('-', '')
    if not PHONE_REGEX.match(phone):
        return False, 'Please enter a valid phone number'
    return True, None


def validate_name(name, field='Name'):
    if not name or not isinstance(name, str):
        return False, f'{field} is required'
    name = name.strip()
    if len(name) < 2:
        return False, f'{field} must be at least 2 characters'
    if len(name) > 50:
        return False, f'{field} must be under 50 characters'
    if not re.match(r'^[a-zA-Z\s\'-]+$', name):
        return False, f'{field} can only contain letters, spaces, hyphens, and apostrophes'
    return True, None


def validate_date(date_str):
    if not date_str:
        return True, None
    try:
        from datetime import datetime
        datetime.strptime(date_str, '%Y-%m-%d')
        return True, None
    except ValueError:
        return False, 'Invalid date format. Use YYYY-MM-DD'


def sanitize_string(value, max_length=255):
    if not value:
        return None
    if not isinstance(value, str):
        return None
    value = value.strip()
    if len(value) > max_length:
        value = value[:max_length]
    return value
