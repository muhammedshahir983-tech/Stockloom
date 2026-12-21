import os
from datetime import timedelta

from dotenv import load_dotenv
from sqlalchemy.engine import URL

load_dotenv()


# Environment configuration
SECRET_KEY = os.getenv("FLASK_SECRET_KEY")

DB_USER = os.getenv("DB_USER")

DB_PASSWORD = (
    os.getenv("DB_PASSWORD")
    if os.getenv("DB_PASSWORD") is not None
    else os.getenv("MYSQL_PASSWORD")
)

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "3307"))
DB_NAME = os.getenv("DB_NAME", "cloudops_db")


# Validate required configuration
if not SECRET_KEY:
    raise RuntimeError(
        "FLASK_SECRET_KEY is missing from your .env file."
    )

if not DB_USER:
    raise RuntimeError(
        "DB_USER is missing from your .env file."
    )

if DB_PASSWORD is None:
    raise RuntimeError(
        "DB_PASSWORD or MYSQL_PASSWORD is missing from your .env file."
    )


class Config:

    # Application security
    SECRET_KEY = SECRET_KEY

    # Database configuration
    SQLALCHEMY_DATABASE_URI = URL.create(
        drivername="mysql+pymysql",
        username=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT,
        database=DB_NAME,
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 1800
    }

    # Session security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    SESSION_COOKIE_SECURE = (
        os.getenv("SESSION_COOKIE_SECURE", "false").lower()
        == "true"
    )

    SESSION_COOKIE_NAME = "stockloom_session"

    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)

    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE
    REMEMBER_COOKIE_SAMESITE = "Lax"

    # CSRF protection
    WTF_CSRF_ENABLED = True

    # Upload restrictions
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024