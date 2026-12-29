"""gspkit 项目配置（Django 5.1 + PostgreSQL 17）。"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY", "dev-only-gspkit-secret-not-for-production"
)
DEBUG = False
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "gsp",
]

MIDDLEWARE = [
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "config.urls"
TEMPLATES = []
WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("GSP_DB_NAME", "gspkit"),
        "USER": os.environ.get("GSP_DB_USER", "postgres"),
        "PASSWORD": os.environ.get("GSP_DB_PASSWORD")
        or os.environ.get("PGPASSWORD", ""),
        "HOST": os.environ.get("GSP_DB_HOST", "127.0.0.1"),
        "PORT": os.environ.get("GSP_DB_PORT", "5433"),
        "CONN_MAX_AGE": 0,
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True
TIME_ZONE = "UTC"
LANGUAGE_CODE = "zh-hans"
