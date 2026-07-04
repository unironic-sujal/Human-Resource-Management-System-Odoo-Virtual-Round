from database.connection import execute_query
from config import Config


class AttendanceModel:

    @staticmethod
    def get_today(employee_id):
        return execute_query(
            "SELECT * FROM attendance WHERE employee_id = %s AND date = CURDATE()",
            (employee_id,), fetch_one=True
        )

    @staticmethod
    def check_in(employee_id):
        existing = AttendanceModel.get_today(employee_id)
        if existing and existing['check_in']:
            return None, 'Already checked in today'

        if existing:
            execute_query(
                "UPDATE attendance SET check_in = CURTIME(), status = 'present' WHERE id = %s",
                (existing['id'],), commit=True
            )
        else:
            execute_query(
                "INSERT INTO attendance (employee_id, date, check_in, status) "
                "VALUES (%s, CURDATE(), CURTIME(), 'present')",
                (employee_id,), commit=True
            )
        return AttendanceModel.get_today(employee_id), None

    @staticmethod
    def check_out(employee_id):
        record = AttendanceModel.get_today(employee_id)
        if not record or not record['check_in']:
            return None, 'Not checked in today'
        if record['check_out']:
            return None, 'Already checked out today'

        execute_query(
            "UPDATE attendance SET check_out = CURTIME(), "
            "work_hours = ROUND(TIMESTAMPDIFF(MINUTE, check_in, CURTIME()) / 60.0, 2), "
            "extra_hours = GREATEST(0, ROUND(TIMESTAMPDIFF(MINUTE, check_in, CURTIME()) / 60.0 - %s, 2)) "
            "WHERE id = %s",
            (Config.STANDARD_WORK_HOURS, record['id']), commit=True
        )

        updated = AttendanceModel.get_today(employee_id)
        if updated and updated['work_hours'] and float(updated['work_hours']) < 4:
            execute_query(
                "UPDATE attendance SET status = 'half_day' WHERE id = %s",
                (updated['id'],), commit=True
            )
            updated = AttendanceModel.get_today(employee_id)

        return updated, None

    @staticmethod
    def get_monthly(employee_id, year, month):
        return execute_query(
            "SELECT * FROM attendance WHERE employee_id = %s "
            "AND YEAR(date) = %s AND MONTH(date) = %s ORDER BY date",
            (employee_id, year, month), fetch_all=True
        )

    @staticmethod
    def get_summary(employee_id, year, month):
        rows = AttendanceModel.get_monthly(employee_id, year, month)
        total_days = len(rows)
        present = sum(1 for r in rows if r['status'] == 'present')
        half = sum(1 for r in rows if r['status'] == 'half_day')
        absent = sum(1 for r in rows if r['status'] == 'absent')
        leave = sum(1 for r in rows if r['status'] == 'leave')
        total_hours = sum(float(r['work_hours'] or 0) for r in rows)
        extra_hours = sum(float(r['extra_hours'] or 0) for r in rows)

        return {
            'total_days': total_days,
            'present': present,
            'half_day': half,
            'absent': absent,
            'leave': leave,
            'total_hours': round(total_hours, 2),
            'extra_hours': round(extra_hours, 2)
        }

    @staticmethod
    def get_all_today(company_id):
        return execute_query(
            "SELECT a.*, ep.first_name, ep.last_name, u.employee_id as login_id "
            "FROM attendance a "
            "JOIN employee_profiles ep ON a.employee_id = ep.id "
            "JOIN users u ON ep.user_id = u.id "
            "WHERE a.date = CURDATE() AND u.company_id = %s "
            "ORDER BY a.check_in DESC",
            (company_id,), fetch_all=True
        )
