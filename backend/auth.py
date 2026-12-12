"""
Layanan Keamanan Autentikasi Admin (Bcrypt Password Hashing + JSON Web Token Bearer Auth)
serta Seeding Otomatis Akun Administrator Default PT Vinix Seven Aurum.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from functools import wraps
from typing import Any, Callable
import bcrypt
from flask import current_app, g, jsonify, request
import jwt

from backend.models import Admin, db


def hash_password(plain_password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except Exception:
        return False


def create_access_token(admin: Admin) -> str:
    now = datetime.now(timezone.utc)
    expires_hours = int(current_app.config.get("JWT_EXPIRES_HOURS", 12))
    payload = {
        "sub": str(admin.id_admin),
        "email": admin.email,
        "nama_lengkap": admin.nama_lengkap,
        "iat": now,
        "exp": now + timedelta(hours=expires_hours),
    }
    secret = current_app.config["JWT_SECRET_KEY"]
    return jwt.encode(payload, secret, algorithm="HS256")


def decode_access_token(token: str) -> dict[str, Any]:
    secret = current_app.config["JWT_SECRET_KEY"]
    return jwt.decode(token, secret, algorithms=["HS256"])


def jwt_required(fn: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        auth_header = request.headers.get("Authorization", "").strip()
        token = ""
        if auth_header.lower().startswith("bearer "):
            token = auth_header[7:].strip()
        elif request.args.get("token"):
            # Mendukung unduhan langsung berkas ekspor/template apabila diperlukan
            token = request.args.get("token", "").strip()

        if not token:
            return (
                jsonify(
                    {
                        "success": False,
                        "error_type": "AUTH_REQUIRED",
                        "message": "Sesi autentikasi tidak ditemukan. Silakan login terlebih dahulu.",
                    }
                ),
                401,
            )

        try:
            payload = decode_access_token(token)
            admin_id = int(payload["sub"])
        except jwt.ExpiredSignatureError:
            return (
                jsonify(
                    {
                        "success": False,
                        "error_type": "TOKEN_EXPIRED",
                        "message": "Sesi login Anda telah berakhir. Silakan login kembali.",
                    }
                ),
                401,
            )
        except Exception:
            return (
                jsonify(
                    {
                        "success": False,
                        "error_type": "INVALID_TOKEN",
                        "message": "Token autentikasi tidak valid.",
                    }
                ),
                401,
            )

        admin = db.session.get(Admin, admin_id)
        if admin is None:
            return (
                jsonify(
                    {
                        "success": False,
                        "error_type": "ADMIN_NOT_FOUND",
                        "message": "Akun administrator tidak ditemukan.",
                    }
                ),
                401,
            )

        g.current_admin = admin
        return fn(*args, **kwargs)

    return wrapper


def seed_default_admin() -> Admin:
    """Memastikan minimal satu akun Admin PT Vinix Seven Aurum tersedia saat sistem dijalankan."""
    default_email = current_app.config["DEFAULT_ADMIN_EMAIL"].strip().lower()
    existing = Admin.query.filter_by(email=default_email).first()
    if existing:
        return existing

    admin = Admin(
        nama_lengkap=current_app.config["DEFAULT_ADMIN_NAME"],
        email=default_email,
        password_hash=hash_password(current_app.config["DEFAULT_ADMIN_PASSWORD"]),
    )
    db.session.add(admin)
    db.session.commit()
    return admin
