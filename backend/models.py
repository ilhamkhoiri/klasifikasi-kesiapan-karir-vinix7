"""
Model Basis Data Relasional SQLAlchemy ORM sesuai Entity Relationship Diagram (ERD):
  1. admins            (id_admin PK)
  2. upload_batches    (id_batch PK, id_admin FK -> admins)
  3. kandidat_asesmen  (id_asesmen PK, id_batch FK -> upload_batches)
  4. hasil_klasifikasi (id_hasil PK, id_asesmen FK & UK -> kandidat_asesmen)
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Enum, Numeric, event
from sqlalchemy.engine import Engine

db = SQLAlchemy()


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection: Any, connection_record: Any) -> None:
    """Pastikan ON DELETE CASCADE aktif juga ketika menggunakan fallback SQLite lokal."""
    module_name = type(dbapi_connection).__module__
    if "sqlite3" in module_name:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _fmt_dt(dt_val: Optional[datetime]) -> Optional[str]:
    if dt_val is None:
        return None
    if dt_val.tzinfo is None:
        return dt_val.replace(tzinfo=timezone.utc).isoformat()
    return dt_val.isoformat()


def _to_float(val: Any, ndigits: int = 2) -> Optional[float]:
    if val is None:
        return None
    return round(float(val), ndigits)


BATCH_STATUS_ENUM = ("pending", "processing", "completed", "failed")
VERDICT_ENUM = ("Sangat Siap", "Siap Masuk Industri", "Hampir Siap", "Perlu Persiapan")


class Admin(db.Model):
    __tablename__ = "admins"

    id_admin = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nama_lengkap = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    batches = db.relationship(
        "UploadBatch",
        back_populates="admin",
        lazy="dynamic",
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id_admin": self.id_admin,
            "nama_lengkap": self.nama_lengkap,
            "email": self.email,
            "created_at": _fmt_dt(self.created_at),
        }


class UploadBatch(db.Model):
    __tablename__ = "upload_batches"

    id_batch = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_admin = db.Column(
        db.Integer,
        db.ForeignKey("admins.id_admin", onupdate="CASCADE", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    nama_file = db.Column(db.String(255), nullable=False)
    total_baris = db.Column(db.Integer, nullable=False, default=0)
    status_proses = db.Column(
        Enum(*BATCH_STATUS_ENUM, name="status_proses_enum"),
        nullable=False,
        default="pending",
    )
    uploaded_at = db.Column(db.DateTime, nullable=False, default=_utcnow, index=True)

    admin = db.relationship("Admin", back_populates="batches")
    kandidat_list = db.relationship(
        "KandidatAsesmen",
        back_populates="batch",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def to_dict(self, verdict_counts: Optional[Dict[str, int]] = None) -> Dict[str, Any]:
        data: Dict[str, Any] = {
            "id_batch": self.id_batch,
            "id_admin": self.id_admin,
            "nama_admin": self.admin.nama_lengkap if self.admin else None,
            "nama_file": self.nama_file,
            "total_baris": self.total_baris,
            "status_proses": self.status_proses,
            "uploaded_at": _fmt_dt(self.uploaded_at),
        }
        if verdict_counts is not None:
            data["verdict_counts"] = verdict_counts
        return data


class KandidatAsesmen(db.Model):
    __tablename__ = "kandidat_asesmen"

    id_asesmen = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_batch = db.Column(
        db.Integer,
        db.ForeignKey("upload_batches.id_batch", onupdate="CASCADE", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    nama_kandidat = db.Column(db.String(100), nullable=False, index=True)
    email_kandidat = db.Column(db.String(100), nullable=True)
    asal_instansi = db.Column(db.String(150), nullable=True, index=True)
    jurusan = db.Column(db.String(100), nullable=True)
    ipk = db.Column(Numeric(3, 2), nullable=True)

    skor_m1 = db.Column(Numeric(5, 2), nullable=False)
    skor_m2 = db.Column(Numeric(5, 2), nullable=False)
    skor_m3 = db.Column(Numeric(5, 2), nullable=False)
    skor_m4 = db.Column(Numeric(5, 2), nullable=False)
    skor_m5 = db.Column(Numeric(5, 2), nullable=False)
    skor_m6 = db.Column(Numeric(5, 2), nullable=False)
    skor_m7 = db.Column(Numeric(5, 2), nullable=False)
    skor_m8 = db.Column(Numeric(5, 2), nullable=False)
    skor_m9 = db.Column(Numeric(5, 2), nullable=False)

    work_values = db.Column(db.String(100), nullable=True)
    work_style = db.Column(db.String(100), nullable=True)
    cognitive_style = db.Column(db.String(100), nullable=True)

    batch = db.relationship("UploadBatch", back_populates="kandidat_list")
    hasil = db.relationship(
        "HasilKlasifikasi",
        back_populates="kandidat",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def to_dict(self, include_batch: bool = True) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "id_asesmen": self.id_asesmen,
            "id_batch": self.id_batch,
            "nama_kandidat": self.nama_kandidat,
            "email_kandidat": self.email_kandidat,
            "asal_instansi": self.asal_instansi,
            "jurusan": self.jurusan,
            "ipk": _to_float(self.ipk, 2),
            "skor_m1": _to_float(self.skor_m1, 2),
            "skor_m2": _to_float(self.skor_m2, 2),
            "skor_m3": _to_float(self.skor_m3, 2),
            "skor_m4": _to_float(self.skor_m4, 2),
            "skor_m5": _to_float(self.skor_m5, 2),
            "skor_m6": _to_float(self.skor_m6, 2),
            "skor_m7": _to_float(self.skor_m7, 2),
            "skor_m8": _to_float(self.skor_m8, 2),
            "skor_m9": _to_float(self.skor_m9, 2),
            "work_values": self.work_values,
            "work_style": self.work_style,
            "cognitive_style": self.cognitive_style,
            "hasil_klasifikasi": self.hasil.to_dict() if self.hasil else None,
        }
        if include_batch and self.batch:
            payload["nama_file_batch"] = self.batch.nama_file
            payload["uploaded_at"] = _fmt_dt(self.batch.uploaded_at)
        return payload


class HasilKlasifikasi(db.Model):
    __tablename__ = "hasil_klasifikasi"

    id_hasil = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_asesmen = db.Column(
        db.Integer,
        db.ForeignKey("kandidat_asesmen.id_asesmen", onupdate="CASCADE", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    verdict_kesiapan = db.Column(
        Enum(*VERDICT_ENUM, name="verdict_kesiapan_enum"),
        nullable=False,
        index=True,
    )
    prob_sangat_siap = db.Column(Numeric(5, 4), nullable=False)
    prob_siap_industri = db.Column(Numeric(5, 4), nullable=False)
    prob_hampir_siap = db.Column(Numeric(5, 4), nullable=False)
    prob_perlu_persiapan = db.Column(Numeric(5, 4), nullable=False)
    classified_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    kandidat = db.relationship("KandidatAsesmen", back_populates="hasil")

    def to_dict(self) -> Dict[str, Any]:
        p_ss = _to_float(self.prob_sangat_siap, 4) or 0.0
        p_si = _to_float(self.prob_siap_industri, 4) or 0.0
        p_hs = _to_float(self.prob_hampir_siap, 4) or 0.0
        p_pp = _to_float(self.prob_perlu_persiapan, 4) or 0.0
        confidence = max(p_ss, p_si, p_hs, p_pp)
        return {
            "id_hasil": self.id_hasil,
            "id_asesmen": self.id_asesmen,
            "verdict_kesiapan": self.verdict_kesiapan,
            "prob_sangat_siap": p_ss,
            "prob_siap_industri": p_si,
            "prob_hampir_siap": p_hs,
            "prob_perlu_persiapan": p_pp,
            "confidence": round(confidence, 4),
            "classified_at": _fmt_dt(self.classified_at),
        }
