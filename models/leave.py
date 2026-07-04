from database.connection import execute_query


class LeaveModel:

    @staticmethod
    def get_leave_types():
        return execute_query("SELECT * FROM leave_types", fetch_all=True)

    @staticmethod
    def get_allocations(employee_id, year):
        return execute_query(
            "SELECT la.*, lt.name as leave_type_name "
            "FROM leave_allocations la "
            "JOIN leave_types lt ON la.leave_type_id = lt.id "
            "WHERE la.employee_id = %s AND la.year = %s",
            (employee_id, year), fetch_all=True
        )

    @staticmethod
    def ensure_allocations(employee_id, year):
        types = LeaveModel.get_leave_types()
        for lt in types:
            existing = execute_query(
                "SELECT id FROM leave_allocations "
                "WHERE employee_id = %s AND leave_type_id = %s AND year = %s",
                (employee_id, lt['id'], year), fetch_one=True
            )
            if not existing:
                execute_query(
                    "INSERT INTO leave_allocations (employee_id, leave_type_id, year, total_days) "
                    "VALUES (%s, %s, %s, %s)",
                    (employee_id, lt['id'], year, lt['default_days']), commit=True
                )

    @staticmethod
    def create_request(employee_id, leave_type_id, start_date, end_date, days, reason=None):
        alloc = execute_query(
            "SELECT * FROM leave_allocations "
            "WHERE employee_id = %s AND leave_type_id = %s AND year = YEAR(%s)",
            (employee_id, leave_type_id, start_date), fetch_one=True
        )

        is_unpaid = execute_query(
            "SELECT name FROM leave_types WHERE id = %s", (leave_type_id,), fetch_one=True
        )

        if is_unpaid and is_unpaid['name'] != 'Unpaid Leave':
            if not alloc:
                return None, 'No leave allocation found for this year'
            remaining = alloc['total_days'] - alloc['used_days']
            if days > remaining:
                return None, f'Insufficient balance. Available: {remaining} days'

        overlap = execute_query(
            "SELECT id FROM leave_requests "
            "WHERE employee_id = %s AND status != 'rejected' "
            "AND ((start_date BETWEEN %s AND %s) OR (end_date BETWEEN %s AND %s) "
            "OR (%s BETWEEN start_date AND end_date))",
            (employee_id, start_date, end_date, start_date, end_date, start_date),
            fetch_one=True
        )
        if overlap:
            return None, 'You already have a leave request overlapping these dates'

        req_id = execute_query(
            "INSERT INTO leave_requests (employee_id, leave_type_id, start_date, end_date, days, reason) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (employee_id, leave_type_id, start_date, end_date, days, reason), commit=True
        )
        return req_id, None

    @staticmethod
    def get_requests(employee_id, year=None):
        if year:
            return execute_query(
                "SELECT lr.*, lt.name as leave_type_name "
                "FROM leave_requests lr "
                "JOIN leave_types lt ON lr.leave_type_id = lt.id "
                "WHERE lr.employee_id = %s AND YEAR(lr.start_date) = %s "
                "ORDER BY lr.created_at DESC",
                (employee_id, year), fetch_all=True
            )
        return execute_query(
            "SELECT lr.*, lt.name as leave_type_name "
            "FROM leave_requests lr "
            "JOIN leave_types lt ON lr.leave_type_id = lt.id "
            "WHERE lr.employee_id = %s ORDER BY lr.created_at DESC",
            (employee_id,), fetch_all=True
        )

    @staticmethod
    def get_pending(company_id):
        return execute_query(
            "SELECT lr.*, lt.name as leave_type_name, "
            "ep.first_name, ep.last_name, u.employee_id as login_id "
            "FROM leave_requests lr "
            "JOIN leave_types lt ON lr.leave_type_id = lt.id "
            "JOIN employee_profiles ep ON lr.employee_id = ep.id "
            "JOIN users u ON ep.user_id = u.id "
            "WHERE lr.status = 'pending' AND u.company_id = %s "
            "ORDER BY lr.created_at ASC",
            (company_id,), fetch_all=True
        )

    @staticmethod
    def approve(request_id, reviewer_id, comment=None):
        req = execute_query(
            "SELECT * FROM leave_requests WHERE id = %s", (request_id,), fetch_one=True
        )
        if not req or req['status'] != 'pending':
            return False, 'Request not found or already processed'

        execute_query(
            "UPDATE leave_requests SET status = 'approved', reviewed_by = %s, "
            "reviewed_at = NOW(), admin_comment = %s WHERE id = %s",
            (reviewer_id, comment, request_id), commit=True
        )

        leave_type = execute_query(
            "SELECT name FROM leave_types WHERE id = %s", (req['leave_type_id'],), fetch_one=True
        )
        if leave_type and leave_type['name'] != 'Unpaid Leave':
            execute_query(
                "UPDATE leave_allocations SET used_days = used_days + %s "
                "WHERE employee_id = %s AND leave_type_id = %s AND year = YEAR(%s)",
                (req['days'], req['employee_id'], req['leave_type_id'], req['start_date']),
                commit=True
            )

        return True, None

    @staticmethod
    def reject(request_id, reviewer_id, comment=None):
        req = execute_query(
            "SELECT * FROM leave_requests WHERE id = %s", (request_id,), fetch_one=True
        )
        if not req or req['status'] != 'pending':
            return False, 'Request not found or already processed'

        execute_query(
            "UPDATE leave_requests SET status = 'rejected', reviewed_by = %s, "
            "reviewed_at = NOW(), admin_comment = %s WHERE id = %s",
            (reviewer_id, comment, request_id), commit=True
        )
        return True, None

    @staticmethod
    def get_calendar_data(company_id, year, month):
        return execute_query(
            "SELECT lr.start_date, lr.end_date, lr.days, lr.status, "
            "lt.name as leave_type_name, ep.first_name, ep.last_name "
            "FROM leave_requests lr "
            "JOIN leave_types lt ON lr.leave_type_id = lt.id "
            "JOIN employee_profiles ep ON lr.employee_id = ep.id "
            "JOIN users u ON ep.user_id = u.id "
            "WHERE u.company_id = %s AND lr.status = 'approved' "
            "AND ((YEAR(lr.start_date) = %s AND MONTH(lr.start_date) = %s) "
            "OR (YEAR(lr.end_date) = %s AND MONTH(lr.end_date) = %s))",
            (company_id, year, month, year, month), fetch_all=True
        )
