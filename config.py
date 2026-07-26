import os
from datetime import timedelta

basedir = os.path.abspath(os.path.dirname(__file__))


def _build_db_uri():
    """
    Priority:
    1. DATABASE_URL env var (use this for filess.io MySQL, e.g.:
       mysql+pymysql://USER:PASSWORD@HOST:PORT/DBNAME)
    2. Fallback to local SQLite so `python app.py` works out of the box
       for quick testing without any external database configured yet.
    """
    url = os.environ.get("DATABASE_URL", "").strip()
    if url:
        # Normalize old-style "mysql://" to the pymysql driver form
        if url.startswith("mysql://"):
            url = url.replace("mysql://", "mysql+pymysql://", 1)
        return url
    return f"sqlite:///{os.path.join(basedir, 'weverse_shop_local.db')}"


class Config:
    # --- Core / Security ---
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-key-please-change-in-production")
    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("FLASK_ENV") == "production"
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)

    # --- Database ---
    SQLALCHEMY_DATABASE_URI = _build_db_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 280,
    }

    # --- Store info ---
    STORE_NAME = "WEVRS SHOP"
    STORE_CURRENCY = "IDR"
    ITEMS_PER_PAGE = 12

    # --- Midtrans ---
    MIDTRANS_SERVER_KEY = os.environ.get("MIDTRANS_SERVER_KEY", "")
    MIDTRANS_CLIENT_KEY = os.environ.get("MIDTRANS_CLIENT_KEY", "")
    MIDTRANS_IS_PRODUCTION = os.environ.get("MIDTRANS_IS_PRODUCTION", "false").lower() == "true"

    # --- Admin bootstrap (only used by `flask create-admin` / first run) ---
    ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@wevrsshop.example")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True


config_map = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
