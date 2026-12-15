"""
Konfigurasi Aplikasi Backend Flask, Koneksi Basis Data (TiDB Cloud Serverless MySQL / MySQL Lokal / SQLite Fallback),
Autentikasi JWT, dan Batas Unggahan Berkas Excel.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
import certifi
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
INSTANCE_DIR = BASE_DIR / "instance"

# Muat variabel lingkungan dari backend/.env atau root .env jika tersedia
load_dotenv(BASE_DIR / ".env")
load_dotenv(ROOT_DIR / ".env")


def _build_database_uri_and_options() -> tuple[str, Dict[str, Any]]:
    raw_url = os.getenv("DATABASE_URL", "").strip()
    engine_options: Dict[str, Any] = {
        "pool_pre_ping": True,
    }

    if not raw_url:
        INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
        sqlite_path = (INSTANCE_DIR / "vinix7_karir.db").as_posix()
        return f"sqlite:///{sqlite_path}", engine_options

    # Normalisasi skema driver MySQL apa pun ke PyMySQL murni Python
    for prefix in ("mysql://", "mysql+mysqlconnector://", "mysql+mysqldb://"):
        if raw_url.startswith(prefix):
            raw_url = "mysql+pymysql://" + raw_url[len(prefix) :]
            break

    engine_options["pool_recycle"] = 280
    use_ssl_env = os.getenv("DB_USE_SSL", "").strip().lower() in {"1", "true", "yes"}

    # Aktifkan sertifikat TLS lintas-OS (certifi) otomatis untuk TiDB Cloud Serverless (port 4000)
    if "tidbcloud.com" in raw_url or use_ssl_env:
        parts = urlsplit(raw_url)
        if parts.query:
            ssl_query_keys = {
                "ssl_ca",
                "ssl-ca",
                "ssl_mode",
                "ssl-mode",
                "ssl_verify_cert",
                "ssl_verify_identity",
            }
            clean_qs = [
                (k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k.lower() not in ssl_query_keys
            ]
            raw_url = urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(clean_qs), parts.fragment))

        ca_path = os.getenv("DB_SSL_CA", certifi.where())
        engine_options["connect_args"] = {
            "ssl": {"ca": ca_path},
            "connect_timeout": 10,
            "read_timeout": 45,
            "write_timeout": 45,
        }

    return raw_url, engine_options


class Config:
    SECRET_KEY: str = os.getenv("SECRET_KEY", "vinix7-aurum-career-readiness-secret-2026")
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", SECRET_KEY)
    JWT_EXPIRES_HOURS: int = int(os.getenv("JWT_EXPIRES_HOURS", "12"))

    SQLALCHEMY_DATABASE_URI, SQLALCHEMY_ENGINE_OPTIONS = _build_database_uri_and_options()
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False

    # Maksimal ukuran berkas Excel unggahan Admin (default 16 MB)
    MAX_CONTENT_LENGTH: int = int(os.getenv("MAX_UPLOAD_MB", "16")) * 1024 * 1024

    # Akun Admin bawaan (diseed otomatis saat tabel masih kosong)
    DEFAULT_ADMIN_NAME: str = os.getenv("DEFAULT_ADMIN_NAME", "Administrator Karir VINIX7")
    DEFAULT_ADMIN_EMAIL: str = os.getenv("DEFAULT_ADMIN_EMAIL", "admin@vinix7.id")
    DEFAULT_ADMIN_PASSWORD: str = os.getenv("DEFAULT_ADMIN_PASSWORD", "AdminVinix7!")

    # Konfigurasi CORS (mendukung localhost Vite & domain produksi Vercel)
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "*")
