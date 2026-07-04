import os
import secrets
import logging
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


def _resolve_jwt_secret():
    from_env = os.getenv('JWT_SECRET_KEY')
    if from_env:
        return from_env

    secret_file = os.path.join(os.path.dirname(__file__), 'jwt_secret.txt')
    if os.path.exists(secret_file):
        with open(secret_file, 'r') as f:
            return f.read().strip()

    logger.warning(
        "No JWT_SECRET_KEY found in environment or file. "
        "Generating ephemeral secret — sessions won't persist across restarts."
    )
    return secrets.token_hex(32)


class Config:
    SECRET_KEY = os.getenv('FLASK_SECRET_KEY', secrets.token_hex(16))
    JWT_SECRET = _resolve_jwt_secret()
    JWT_ALGORITHM = 'HS256'
    JWT_EXPIRY_HOURS = 8

    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_PORT = int(os.getenv('DB_PORT', 3306))
    DB_USER = os.getenv('DB_USER', 'root')
    DB_PASSWORD = os.getenv('DB_PASSWORD', 'admin@123')
    DB_NAME = os.getenv('DB_NAME', 'hrms_db')

    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5MB limit
    ALLOWED_IMAGE_TYPES = {'png', 'jpg', 'jpeg', 'webp'}
    ALLOWED_DOC_TYPES = {'pdf', 'doc', 'docx', 'txt'}

    COMPANY_CODE = 'OI'
    STANDARD_WORK_HOURS = 8

    SMTP_SERVER = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
    SMTP_PORT = int(os.getenv('SMTP_PORT', 587))
    SMTP_EMAIL = os.getenv('SMTP_EMAIL', '')
    SMTP_PASSWORD = os.getenv('SMTP_PASSWORD', '')
