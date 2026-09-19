"""
config.py — Configurações do Estagify Backend
"""
import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


class Config:
    # Flask
    SECRET_KEY = os.environ.get("SECRET_KEY", "estagify-dev-secret-key")
    DEBUG = False
    TESTING = False

    # Banco de dados (SQLite em instance/estagify.db)
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "sqlite:///" + os.path.join(os.path.dirname(__file__), "instance", "estagify.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # JWT
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "estagify-jwt-dev-key")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=8)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)
    JWT_TOKEN_LOCATION = ["headers"]
    JWT_HEADER_NAME = "Authorization"
    JWT_HEADER_TYPE = "Bearer"

    # Upload de arquivos e PDFs (em instance/)
    INSTANCE_DIR = os.path.join(os.path.dirname(__file__), "instance")
    UPLOAD_FOLDER = os.path.join(INSTANCE_DIR, "uploads")
    PDF_FOLDER = os.path.join(INSTANCE_DIR, "pdfs")
    CERT_FOLDER = os.path.join(INSTANCE_DIR, "certs")
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB

    # pyHanko / Assinatura Digital
    PYHANKO_PASSPHRASE = os.environ.get("PYHANKO_PASSPHRASE", "estagify-secure-pass")

    # Rate limiting
    RATELIMIT_DEFAULT = "200 per day;50 per hour"
    RATELIMIT_STORAGE_URL = "memory://"

    # Flask-Admin
    FLASK_ADMIN_SWATCH = "flatly"


class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_ECHO = False


class ProductionConfig(Config):
    DEBUG = False
    SQLALCHEMY_ECHO = False


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=5)


config_map = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
    "default": DevelopmentConfig,
}


def get_config():
    env = os.environ.get("FLASK_ENV", "development")
    return config_map.get(env, DevelopmentConfig)
