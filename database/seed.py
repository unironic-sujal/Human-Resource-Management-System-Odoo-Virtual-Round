import os
import sys
import mysql.connector

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import Config


def init_database():
    conn = mysql.connector.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD
    )
    cursor = conn.cursor()

    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    with open(schema_path, 'r') as f:
        sql = f.read()

    for statement in sql.split(';'):
        stmt = statement.strip()
        if stmt:
            try:
                cursor.execute(stmt)
            except mysql.connector.errors.ProgrammingError as e:
                if e.errno == 1050 or e.errno == 1061:  # table/index already exists
                    pass
                else:
                    raise

    conn.commit()
    cursor.close()
    conn.close()
    print('[OK] Database schema created successfully.')


def seed_leave_types():
    from database.connection import execute_query

    types = [
        ('Paid Time Off', 24),
        ('Sick Leave', 7),
        ('Unpaid Leave', 0),
    ]

    for name, days in types:
        existing = execute_query(
            "SELECT id FROM leave_types WHERE name = %s", (name,), fetch_one=True
        )
        if not existing:
            execute_query(
                "INSERT INTO leave_types (name, default_days) VALUES (%s, %s)",
                (name, days), commit=True
            )
            print(f'  -> Seeded leave type: {name} ({days} days)')
        else:
            print(f'  -> Leave type already exists: {name}')


def seed_company():
    from database.connection import execute_query

    existing = execute_query(
        "SELECT id FROM companies WHERE code = %s", (Config.COMPANY_CODE,), fetch_one=True
    )
    if not existing:
        execute_query(
            "INSERT INTO companies (name, code) VALUES (%s, %s)",
            ('Odoo India', Config.COMPANY_CODE), commit=True
        )
        print('  -> Seeded default company: Odoo India (OI)')
    else:
        print('  -> Company already exists: Odoo India')


if __name__ == '__main__':
    print('Initializing HRMS database...\n')
    init_database()
    print()
    print('Seeding data...')
    seed_company()
    seed_leave_types()
    print('\nDone! Database is ready.')
