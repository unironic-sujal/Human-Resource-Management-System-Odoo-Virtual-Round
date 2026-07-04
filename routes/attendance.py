from datetime import datetime
from flask import Blueprint, request, jsonify
from middleware.auth import login_required, admin_required, get_current_user
from models.attendance import AttendanceModel
from models.employee import EmployeeModel

attendance_bp = Blueprint('attendance', __name__, url_prefix='/api/attendance')


@attendance_bp.route('/status', methods=['GET'])
@login_required
def get_status():
    user = get_current_user()
    profile = EmployeeModel.get_by_user_id(user['user_id'])
    if not profile:
        return jsonify({'checked_in': False})

    record = AttendanceModel.get_today(profile['id'])
    if record and record['check_in'] and not record['check_out']:
        check_in_str = str(record['check_in'])
        today = datetime.now().strftime('%Y-%m-%d')
        return jsonify({
            'checked_in': True,
            'check_in_time': today + 'T' + check_in_str
        })

    return jsonify({'checked_in': False, 'record': format_record(record) if record else None})


@attendance_bp.route('/check-in', methods=['POST'])
@login_required
def check_in():
    user = get_current_user()
    profile = EmployeeModel.get_by_user_id(user['user_id'])
    if not profile:
        return jsonify({'error': 'Profile not found'}), 404

    record, err = AttendanceModel.check_in(profile['id'])
    if err:
        return jsonify({'error': err}), 400

    return jsonify({'message': 'Checked in', 'record': format_record(record)})


@attendance_bp.route('/check-out', methods=['POST'])
@login_required
def check_out():
    user = get_current_user()
    profile = EmployeeModel.get_by_user_id(user['user_id'])
    if not profile:
        return jsonify({'error': 'Profile not found'}), 404

    record, err = AttendanceModel.check_out(profile['id'])
    if err:
        return jsonify({'error': err}), 400

    return jsonify({
        'message': 'Checked out',
        'work_hours': float(record['work_hours']) if record['work_hours'] else 0,
        'extra_hours': float(record['extra_hours']) if record['extra_hours'] else 0
    })


@attendance_bp.route('/monthly', methods=['GET'])
@login_required
def get_monthly():
    user = get_current_user()
    profile = EmployeeModel.get_by_user_id(user['user_id'])
    if not profile:
        return jsonify({'error': 'Profile not found'}), 404

    year = request.args.get('year', datetime.now().year, type=int)
    month = request.args.get('month', datetime.now().month, type=int)

    records = AttendanceModel.get_monthly(profile['id'], year, month)
    summary = AttendanceModel.get_summary(profile['id'], year, month)

    return jsonify({
        'records': [format_record(r) for r in records],
        'summary': summary
    })


@attendance_bp.route('/today', methods=['GET'])
@admin_required
def get_today_all():
    user = get_current_user()
    records = AttendanceModel.get_all_today(user['company_id'])

    result = []
    for r in records:
        item = format_record(r)
        item['first_name'] = r['first_name']
        item['last_name'] = r['last_name']
        item['login_id'] = r['login_id']
        result.append(item)

    return jsonify({'records': result})


def format_record(r):
    if not r:
        return None
    return {
        'id': r['id'],
        'date': str(r['date']),
        'check_in': str(r['check_in']) if r['check_in'] else None,
        'check_out': str(r['check_out']) if r['check_out'] else None,
        'work_hours': float(r['work_hours']) if r['work_hours'] else None,
        'extra_hours': float(r['extra_hours']) if r['extra_hours'] else 0,
        'status': r['status']
    }
