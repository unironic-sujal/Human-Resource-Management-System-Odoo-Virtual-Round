from datetime import date
from database.connection import execute_query


def generate_employee_id(first_name, last_name, company_id):
    """
    Format: [CompanyCode][First2ofFirstName][First2ofLastName][Year][4-digit serial]
    Example: OIJODO20220001
    """
    company = execute_query(
        "SELECT code FROM companies WHERE id = %s", (company_id,), fetch_one=True
    )
    prefix = company['code'].upper() if company else 'OI'

    fn = first_name.upper()[:2].ljust(2, 'X')
    ln = last_name.upper()[:2].ljust(2, 'X')

    year = date.today().year

    tracker = execute_query(
        "SELECT id, last_serial FROM id_serial_tracker WHERE company_id = %s AND year = %s",
        (company_id, year), fetch_one=True
    )

    if tracker:
        new_serial = tracker['last_serial'] + 1
        execute_query(
            "UPDATE id_serial_tracker SET last_serial = %s WHERE id = %s",
            (new_serial, tracker['id']), commit=True
        )
    else:
        new_serial = 1
        execute_query(
            "INSERT INTO id_serial_tracker (company_id, year, last_serial) VALUES (%s, %s, %s)",
            (company_id, year, new_serial), commit=True
        )

    serial_str = str(new_serial).zfill(4)

    return f"{prefix}{fn}{ln}{year}{serial_str}"
