from datetime import datetime, date
from flask import Blueprint, request, jsonify
from middleware.auth import login_required, admin_required, get_current_user
from models.leave import LeaveModel
from models.employee import EmployeeModel
from utils.validators import sanitize_string

leave_bp = Blueprint('leave', __name__, url_prefix='/api/leave')


@leave_bp.route('/types', methods=['GET'])
@login_required
def get_types():
    types = LeaveModel.get_leave_types()
    return jsonify({'types': [{'id': t['id'], 'name': t['name'], 'default_days': t['default_days']} for t in types]})


@leave_bp.route('/allocations', methods=['GET'])
@login_required
def get_allocations():
    user = get_current_user()
    profile = EmployeeModel.get_by_user_id(user['user_id'])
    if not profile:
        return jsonify({'error': 'Profile not found'}), 404

    year = request.args.get('year', date.today().year, type=int)
    LeaveModel.ensure_allocations(profile['id'], year)
    allocs = LeaveModel.get_allocations(profile['id'], year)

    return jsonify({
        'allocations': [{
            'id': a['id'],
            'leave_type': a['leave_type_name'],
            'total': a['total_days'],
            'used': a['used_days'],
            'remaining': a['total_days'] - a['used_days']
        } for a in allocs],
        'year': year
    })


@leave_bp.route('/request', methods=['POST'])
@login_required
def create_request():
    user = get_current_user()
    profile = EmployeeModel.get_by_user_id(user['user_id'])
    if not profile:
        return jsonify({'error': 'Profile not found'}), 404

    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body required'}), 400

    leave_type_id = data.get('leave_type_id')
    start = data.get('start_date')
    end = data.get('end_date')
    reason = sanitize_string(data.get('reason', ''), 500)

    if not all([leave_type_id, start, end]):
        return jsonify({'error': 'Leave type, start date and end date are required'}), 400

    try:
        s = datetime.strptime(start, '%Y-%m-%d').date()
        e = datetime.strptime(end, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400

    if e < s:
        return jsonify({'error': 'End date must be on or after start date'}), 400

    days = (e - s).days + 1

    req_id, err = LeaveModel.create_request(profile['id'], leave_type_id, start, end, days, reason)
    if err:
        return jsonify({'error': err}), 400

    return jsonify({'message': 'Leave request submitted', 'request_id': req_id}), 201


@leave_bp.route('/requests', methods=['GET'])
@login_required
def get_requests():
    user = get_current_user()
    profile = EmployeeModel.get_by_user_id(user['user_id'])
    if not profile:
        return jsonify({'error': 'Profile not found'}), 404

    year = request.args.get('year', type=int)
    reqs = LeaveModel.get_requests(profile['id'], year)

    return jsonify({
        'requests': [format_request(r) for r in reqs]
    })


@leave_bp.route('/pending', methods=['GET'])
@admin_required
def get_pending():
    user = get_current_user()
    pending = LeaveModel.get_pending(user['company_id'])

    result = []
    for r in pending:
        item = format_request(r)
        item['first_name'] = r['first_name']
        item['last_name'] = r['last_name']
        item['login_id'] = r['login_id']
        result.append(item)

    return jsonify({'requests': result})


@leave_bp.route('/<int:req_id>/approve', methods=['POST'])
@admin_required
def approve_request(req_id):
    user = get_current_user()
    data = request.get_json() or {}
    comment = sanitize_string(data.get('comment', ''), 500)

    ok, err = LeaveModel.approve(req_id, user['user_id'], comment)
    if not ok:
        return jsonify({'error': err}), 400
    return jsonify({'message': 'Leave request approved'})


@leave_bp.route('/<int:req_id>/reject', methods=['POST'])
@admin_required
def reject_request(req_id):
    user = get_current_user()
    data = request.get_json() or {}
    comment = sanitize_string(data.get('comment', ''), 500)

    ok, err = LeaveModel.reject(req_id, user['user_id'], comment)
    if not ok:
        return jsonify({'error': err}), 400
    return jsonify({'message': 'Leave request rejected'})


@leave_bp.route('/calendar', methods=['GET'])
@login_required
def get_calendar():
    user = get_current_user()
    year = request.args.get('year', date.today().year, type=int)
    month = request.args.get('month', date.today().month, type=int)

    data = LeaveModel.get_calendar_data(user['company_id'], year, month)
    events = []
    for d in data:
        events.append({
            'employee': d['first_name'] + ' ' + d['last_name'],
            'type': d['leave_type_name'],
            'start': str(d['start_date']),
            'end': str(d['end_date']),
            'days': float(d['days'])
        })

    return jsonify({'events': events})


def format_request(r):
    return {
        'id': r['id'],
        'leave_type': r['leave_type_name'],
        'start_date': str(r['start_date']),
        'end_date': str(r['end_date']),
        'days': float(r['days']),
        'reason': r['reason'],
        'status': r['status'],
        'admin_comment': r.get('admin_comment'),
        'created_at': str(r['created_at']) if r.get('created_at') else None
    }
