import os
import secrets
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


def _require_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Variável de ambiente obrigatória ausente: {name}")
    return value


class Config:
    DEBUG = False
    TESTING = False

    INSTANCE_DIR = os.environ.get("INSTANCE_DIR", os.path.join(BASE_DIR, "instance"))
    UPLOAD_FOLDER = os.path.join(INSTANCE_DIR, "uploads")
    PDF_FOLDER = os.path.join(INSTANCE_DIR, "pdfs")
    CERT_FOLDER = os.path.join(INSTANCE_DIR, "certs")
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "sqlite:///" + os.path.join(INSTANCE_DIR, "estagify.db"),
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=30)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)
    JWT_TOKEN_LOCATION = ["headers"]
    JWT_HEADER_NAME = "Authorization"
    JWT_HEADER_TYPE = "Bearer"

    RATELIMIT_DEFAULT = "200 per day;50 per hour"
    RATELIMIT_STORAGE_URL = os.environ.get("RATELIMIT_STORAGE_URL", "memory://")

    FLASK_ADMIN_SWATCH = "flatly"


class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_ECHO = False
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY") or secrets.token_hex(32)
    PYHANKO_PASSPHRASE = os.environ.get("PYHANKO_PASSPHRASE", "")


class ProductionConfig(Config):
    DEBUG = False
    SQLALCHEMY_ECHO = False
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    def __init__(self):
        self.SECRET_KEY = _require_env("SECRET_KEY")
        self.JWT_SECRET_KEY = _require_env("JWT_SECRET_KEY")
        self.PYHANKO_PASSPHRASE = _require_env("PYHANKO_PASSPHRASE")
        self.SQLALCHEMY_DATABASE_URI = _require_env("DATABASE_URL")


class TestingConfig(Config):
    TESTING = True
    SECRET_KEY = "test-secret-key"
    JWT_SECRET_KEY = "test-jwt-secret-key"
    PYHANKO_PASSPHRASE = ""
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=5)


config_map = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}


def get_config():
    env = os.environ.get("FLASK_ENV", "production").lower()
    if env not in config_map:
        raise RuntimeError(f"FLASK_ENV inválido: {env}")
    cfg = config_map[env]
    return cfg() if env == "production" else cfg
