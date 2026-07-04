from database.connection import execute_query


class EmployeeModel:

    @staticmethod
    def get_all(company_id):
        return execute_query(
            "SELECT ep.*, u.employee_id as login_id, u.email, u.role "
            "FROM employee_profiles ep "
            "JOIN users u ON ep.user_id = u.id "
            "WHERE u.company_id = %s "
            "ORDER BY ep.first_name, ep.last_name",
            (company_id,), fetch_all=True
        )

    @staticmethod
    def get_by_id(profile_id):
        return execute_query(
            "SELECT ep.*, u.employee_id as login_id, u.email, u.role, u.company_id, u.is_first_login "
            "FROM employee_profiles ep "
            "JOIN users u ON ep.user_id = u.id "
            "WHERE ep.id = %s",
            (profile_id,), fetch_one=True
        )

    @staticmethod
    def get_by_user_id(user_id):
        return execute_query(
            "SELECT ep.*, u.employee_id as login_id, u.email, u.role, u.company_id "
            "FROM employee_profiles ep "
            "JOIN users u ON ep.user_id = u.id "
            "WHERE ep.user_id = %s",
            (user_id,), fetch_one=True
        )

    @staticmethod
    def create(user_id, first_name, last_name, **kwargs):
        fields = ['user_id', 'first_name', 'last_name']
        values = [user_id, first_name, last_name]

        optional = [
            'phone', 'job_position', 'department', 'location',
            'date_of_joining', 'manager_id'
        ]
        for key in optional:
            if key in kwargs and kwargs[key] is not None:
                fields.append(key)
                values.append(kwargs[key])

        placeholders = ', '.join(['%s'] * len(fields))
        columns = ', '.join(fields)

        return execute_query(
            f"INSERT INTO employee_profiles ({columns}) VALUES ({placeholders})",
            tuple(values), commit=True
        )

    @staticmethod
    def update(profile_id, data):
        if not data:
            return
        updates = []
        values = []
        for key, val in data.items():
            updates.append(f"{key} = %s")
            values.append(val)
        values.append(profile_id)
        execute_query(
            f"UPDATE employee_profiles SET {', '.join(updates)} WHERE id = %s",
            tuple(values), commit=True
        )

    @staticmethod
    def delete(profile_id):
        profile = execute_query(
            "SELECT user_id FROM employee_profiles WHERE id = %s",
            (profile_id,), fetch_one=True
        )
        if profile:
            execute_query("DELETE FROM users WHERE id = %s", (profile['user_id'],), commit=True)

    @staticmethod
    def get_attendance_status(profile_id):
        row = execute_query(
            "SELECT status FROM attendance WHERE employee_id = %s AND date = CURDATE()",
            (profile_id,), fetch_one=True
        )
        if not row:
            leave = execute_query(
                "SELECT id FROM leave_requests "
                "WHERE employee_id = %s AND status = 'approved' "
                "AND CURDATE() BETWEEN start_date AND end_date",
                (profile_id,), fetch_one=True
            )
            return 'leave' if leave else 'absent'
        return row['status']

    @staticmethod
    def search(company_id, query):
        like = f"%{query}%"
        return execute_query(
            "SELECT ep.*, u.employee_id as login_id, u.email, u.role "
            "FROM employee_profiles ep "
            "JOIN users u ON ep.user_id = u.id "
            "WHERE u.company_id = %s AND ("
            "  ep.first_name LIKE %s OR ep.last_name LIKE %s "
            "  OR u.employee_id LIKE %s OR ep.department LIKE %s"
            ") ORDER BY ep.first_name",
            (company_id, like, like, like, like), fetch_all=True
        )

    @staticmethod
    def get_skills(profile_id):
        return execute_query(
            "SELECT * FROM skills WHERE employee_id = %s", (profile_id,), fetch_all=True
        )

    @staticmethod
    def add_skill(profile_id, skill_name):
        return execute_query(
            "INSERT INTO skills (employee_id, skill_name) VALUES (%s, %s)",
            (profile_id, skill_name), commit=True
        )

    @staticmethod
    def remove_skill(skill_id, profile_id):
        execute_query(
            "DELETE FROM skills WHERE id = %s AND employee_id = %s",
            (skill_id, profile_id), commit=True
        )

    @staticmethod
    def get_certifications(profile_id):
        return execute_query(
            "SELECT * FROM certifications WHERE employee_id = %s", (profile_id,), fetch_all=True
        )

    @staticmethod
    def add_certification(profile_id, name, issued_by=None, issue_date=None):
        return execute_query(
            "INSERT INTO certifications (employee_id, name, issued_by, issue_date) "
            "VALUES (%s, %s, %s, %s)",
            (profile_id, name, issued_by, issue_date), commit=True
        )

    @staticmethod
    def remove_certification(cert_id, profile_id):
        execute_query(
            "DELETE FROM certifications WHERE id = %s AND employee_id = %s",
            (cert_id, profile_id), commit=True
        )
