from contextlib import contextmanager

import psycopg2

from .config import Config


@contextmanager
def get_db_connection():
    conn = None
    try:
        conn = psycopg2.connect(**Config.db_dsn())
        yield conn
    finally:
        if conn is not None:
            conn.close()


def get_user_role(email):
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT Email FROM Renter WHERE Email = %s', (email,))
            if cur.fetchone():
                return 'renter'
            cur.execute('SELECT Email FROM Agent WHERE Email = %s', (email,))
            if cur.fetchone():
                return 'agent'
    return None
