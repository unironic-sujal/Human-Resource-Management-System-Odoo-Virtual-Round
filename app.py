import os
import logging
from flask import Flask, send_from_directory
from config import Config

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)

app = Flask(__name__)
app.config.from_object(Config)
app.config['MAX_CONTENT_LENGTH'] = Config.MAX_CONTENT_LENGTH

os.makedirs(os.path.join(Config.UPLOAD_FOLDER, 'avatars'), exist_ok=True)
os.makedirs(os.path.join(Config.UPLOAD_FOLDER, 'logos'), exist_ok=True)
os.makedirs(os.path.join(Config.UPLOAD_FOLDER, 'documents'), exist_ok=True)

from routes.auth import auth_bp
from routes.employees import employees_bp
from routes.attendance import attendance_bp
from routes.leave import leave_bp
from routes.salary import salary_bp
from routes.pages import pages_bp

app.register_blueprint(auth_bp)
app.register_blueprint(employees_bp)
app.register_blueprint(attendance_bp)
app.register_blueprint(leave_bp)
app.register_blueprint(salary_bp)
app.register_blueprint(pages_bp)


@app.route('/uploads/<path:filename>')
def serve_upload(filename):
    return send_from_directory(
        Config.UPLOAD_FOLDER, filename,
        max_age=3600,
        conditional=True
    )


@app.after_request
def set_security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
    csp = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' https://fonts.googleapis.com 'unsafe-inline'; "
        "font-src 'self' https://fonts.gstatic.com; "
        "img-src 'self' data:; "
        "object-src 'none'; "
        "frame-ancestors 'none';"
    )
    response.headers['Content-Security-Policy'] = csp
    return response


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
