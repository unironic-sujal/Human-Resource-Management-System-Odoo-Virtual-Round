from flask import Blueprint, render_template, redirect, request
from middleware.auth import login_required, get_current_user

pages_bp = Blueprint('pages', __name__)


@pages_bp.route('/')
def index():
    return redirect('/login')


@pages_bp.route('/login')
def login_page():
    return render_template('login.html')


@pages_bp.route('/register')
def register_page():
    return render_template('register.html')


@pages_bp.route('/dashboard')
@login_required
def dashboard_page():
    return render_template('dashboard.html', active_page='employees')


@pages_bp.route('/profile')
@login_required
def profile_page():
    return render_template('profile.html', active_page='profile')


@pages_bp.route('/employees/<int:emp_id>')
@login_required
def employee_view_page(emp_id):
    return render_template('employee_view.html', active_page='employees', employee_id=emp_id)


@pages_bp.route('/attendance')
@login_required
def attendance_page():
    return render_template('attendance.html', active_page='attendance')


@pages_bp.route('/time-off')
@login_required
def timeoff_page():
    return render_template('time_off.html', active_page='timeoff')
