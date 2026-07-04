import mysql.connector
from mysql.connector import pooling
from config import Config

_pool = None


def _get_pool():
    global _pool
    if _pool is None:
        _pool = pooling.MySQLConnectionPool(
            pool_name='hrms_pool',
            pool_size=5,
            pool_reset_session=True,
            host=Config.DB_HOST,
            port=Config.DB_PORT,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD,
            database=Config.DB_NAME,
            charset='utf8mb4',
            collation='utf8mb4_unicode_ci',
            autocommit=False
        )
    return _pool


def get_db():
    return _get_pool().get_connection()


def close_db(conn):
    if conn and conn.is_connected():
        conn.close()


def execute_query(query, params=None, fetch_one=False, fetch_all=False, commit=False):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(query, params or ())

        result = None
        if fetch_one:
            result = cursor.fetchone()
        elif fetch_all:
            result = cursor.fetchall()

        if commit:
            conn.commit()
            result = cursor.lastrowid if result is None else result

        return result
    except mysql.connector.Error:
        conn.rollback()
        raise
    finally:
        cursor.close()
        close_db(conn)
