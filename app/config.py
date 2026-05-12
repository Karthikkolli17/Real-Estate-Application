import os


class Config:
    # Dev-only fallback so `python run.py` works without a .env.
    # In production, set SECRET_KEY to a random value via the environment.
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me-in-production")

    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "5433"))
    DB_NAME = os.getenv("DB_NAME", "realestate_db")
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")

    @classmethod
    def db_dsn(cls):
        return dict(
            host=cls.DB_HOST,
            port=cls.DB_PORT,
            database=cls.DB_NAME,
            user=cls.DB_USER,
            password=cls.DB_PASSWORD,
        )
