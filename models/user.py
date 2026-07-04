from database.connection import execute_query


class UserModel:

    @staticmethod
    def find_by_email(email):
        return execute_query(
            "SELECT * FROM users WHERE email = %s", (email,), fetch_one=True
        )

    @staticmethod
    def find_by_employee_id(employee_id):
        return execute_query(
            "SELECT * FROM users WHERE employee_id = %s", (employee_id,), fetch_one=True
        )

    @staticmethod
    def find_by_id(user_id):
        return execute_query(
            "SELECT id, employee_id, email, role, is_verified, is_first_login, company_id "
            "FROM users WHERE id = %s",
            (user_id,), fetch_one=True
        )

    @staticmethod
    def create(employee_id, email, password_hash, role, company_id):
        return execute_query(
            "INSERT INTO users (employee_id, email, password_hash, role, company_id) "
            "VALUES (%s, %s, %s, %s, %s)",
            (employee_id, email, password_hash, role, company_id),
            commit=True
        )

    @staticmethod
    def update_password(user_id, new_hash):
        execute_query(
            "UPDATE users SET password_hash = %s, is_first_login = 0 WHERE id = %s",
            (new_hash, user_id), commit=True
        )

    @staticmethod
    def verify_email(user_id):
        execute_query(
            "UPDATE users SET is_verified = 1 WHERE id = %s",
            (user_id,), commit=True
        )

    @staticmethod
    def get_company(company_id):
        return execute_query(
            "SELECT * FROM companies WHERE id = %s", (company_id,), fetch_one=True
        )
