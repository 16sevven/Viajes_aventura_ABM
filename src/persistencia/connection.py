import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from dotenv import load_dotenv

try:
    from pymysql import MySQLError
except ImportError:
    class MySQLError(Exception):
        pass

DatabaseError = (sqlite3.Error, MySQLError)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / '.env')


def get_engine():
    return os.getenv('DB_ENGINE', 'sqlite').strip().lower()


def open_connection():
    engine = get_engine()
    if engine == 'sqlite':
        name = Path(os.getenv('DB_NAME', 'viajes_aventura.db'))
        if not name.is_absolute():
            name = PROJECT_ROOT / name
        conn = sqlite3.connect(str(name), timeout=20)
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA foreign_keys = ON')
        conn.execute('PRAGMA busy_timeout = 20000')
        return conn
    if engine == 'mysql':
        import pymysql
        return pymysql.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            port=int(os.getenv('DB_PORT', '3306')),
            user=os.getenv('DB_USER', ''),
            password=os.getenv('DB_PASSWORD', ''),
            database=os.getenv('DB_NAME', 'viajes_aventura'),
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=False,
        )
    raise ValueError('DB_ENGINE debe ser sqlite o mysql.')


class DatabaseSession:
    def __init__(self, connection):
        self.connection = connection
        self.marker = '?' if get_engine() == 'sqlite' else '%s'
        self.lock_rows = ' FOR UPDATE' if get_engine() == 'mysql' else ''

    def _statement(self, sql):
        return sql.replace('?', self.marker)

    def execute(self, sql, params=()):
        cursor = self.connection.cursor()
        try:
            cursor.execute(self._statement(sql), params)
            return cursor.rowcount, cursor.lastrowid
        finally:
            cursor.close()

    def one(self, sql, params=()):
        cursor = self.connection.cursor()
        try:
            cursor.execute(self._statement(sql), params)
            row = cursor.fetchone()
            return dict(row) if row is not None else None
        finally:
            cursor.close()

    def all(self, sql, params=()):
        cursor = self.connection.cursor()
        try:
            cursor.execute(self._statement(sql), params)
            return [dict(row) for row in cursor.fetchall()]
        finally:
            cursor.close()

    def value(self, sql, params=()):
        row = self.one(sql, params)
        return next(iter(row.values())) if row else None


@contextmanager
def session(write=False):
    connection = open_connection()
    try:
        if write and get_engine() == 'sqlite':
            connection.execute('BEGIN IMMEDIATE')
        db = DatabaseSession(connection)
        yield db
        if write:
            connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
