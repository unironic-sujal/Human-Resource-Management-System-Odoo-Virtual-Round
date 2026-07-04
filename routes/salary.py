from flask import Blueprint, request, jsonify
from middleware.auth import login_required, admin_required, get_current_user
from models.salary import SalaryModel
from models.employee import EmployeeModel

salary_bp = Blueprint('salary', __name__, url_prefix='/api/salary')


@salary_bp.route('/<int:emp_id>', methods=['GET'])
@login_required
def get_salary(emp_id):
    emp = EmployeeModel.get_by_id(emp_id)
    if not emp:
        return jsonify({'error': 'Employee not found'}), 404

    user = get_current_user()
    is_own = emp['user_id'] == user['user_id']
    is_admin = user['role'] == 'admin'

    if not is_own and not is_admin:
        return jsonify({'error': 'Access denied'}), 403

    salary = SalaryModel.get_by_employee(emp_id)
    if not salary:
        return jsonify({'salary': None})

    result = {
        'id': salary['id'],
        'monthly_wage': float(salary['monthly_wage']),
        'working_days_per_week': salary['working_days_per_week'],
        'break_time_hours': float(salary['break_time_hours']),
        'basic_percentage': float(salary['basic_percentage']),
        'hra_percentage': float(salary['hra_percentage']),
        'standard_allowance': float(salary['standard_allowance']),
        'perf_bonus_percentage': float(salary['perf_bonus_percentage']),
        'lta_percentage': float(salary['lta_percentage']),
        'pf_employee_pct': float(salary['pf_employee_pct']),
        'pf_employer_pct': float(salary['pf_employer_pct']),
        'professional_tax': float(salary['professional_tax']),
        'breakdown': SalaryModel.compute_breakdown(salary)
    }

    return jsonify({'salary': result})


@salary_bp.route('/<int:emp_id>', methods=['PUT'])
@admin_required
def update_salary(emp_id):
    emp = EmployeeModel.get_by_id(emp_id)
    if not emp:
        return jsonify({'error': 'Employee not found'}), 404

    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body required'}), 400

    wage = data.get('monthly_wage')
    if wage is not None and (not isinstance(wage, (int, float)) or wage < 0):
        return jsonify({'error': 'Monthly wage must be a positive number'}), 422

    SalaryModel.upsert(emp_id, data)

    salary = SalaryModel.get_by_employee(emp_id)
    return jsonify({
        'message': 'Salary structure updated',
        'breakdown': SalaryModel.compute_breakdown(salary)
    })
