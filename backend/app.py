"""
Aplikasi Utama REST API Flask - Sistem Klasifikasi Tingkat Kesiapan Karir
Menggunakan Algoritma Naive Bayes Berdasarkan Metrik Asesmen Pengguna Platform PT Vinix Seven Aurum.

Mencakup seluruh Use Case & Flowchart Sistem:
  - Autentikasi Admin (Login, Profil Sesi, Logout)
  - Dashboard Statistik & Metrik Evaluasi KDD Confusion Matrix
  - Unggah Berkas Excel (Validasi Format/Ukuran + Validasi Struktur Kolom + Klasifikasi Hybrid Naive Bayes)
  - Pengelolaan Riwayat Batch & Data Kandidat Hasil Klasifikasi (Pencarian, Filter, Detail, Hapus)
  - Ekspor Laporan Hasil Klasifikasi (.xlsx & .csv) serta Unduh Template Excel
"""

from __future__ import annotations

from datetime import datetime, timezone
import io
import os
from pathlib import Path
from typing import Any, Dict, List, Optional
from flask import Flask, g, jsonify, request, send_file
from flask_cors import CORS
from sqlalchemy import delete, func, insert, or_
from sqlalchemy.exc import OperationalError, ProgrammingError
from sqlalchemy.orm import joinedload
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.utils import secure_filename

from backend.auth import create_access_token, jwt_required, seed_default_admin, verify_password
from backend.config import ROOT_DIR, Config
from backend.exporter import build_csv_bytes, build_template_xlsx_bytes, build_xlsx_bytes
from backend.ml.predictor import (
    FileValidationError,
    NaiveBayesPredictorService,
    StructureValidationError,
)
from backend.ml.schema_mapper import CLASS_LABELS, METRIC_LABELS
from backend.models import Admin, HasilKlasifikasi, KandidatAsesmen, UploadBatch, db


def _apply_result_filters(
    query: Any,
    batch_id: Optional[int],
    verdict: Optional[str],
    search: Optional[str],
) -> Any:
    if batch_id is not None:
        query = query.filter(KandidatAsesmen.id_batch == batch_id)
    if verdict and verdict in CLASS_LABELS:
        query = query.filter(HasilKlasifikasi.verdict_kesiapan == verdict)
    if search:
        pattern = f"%{search.lower()}%"
        query = query.filter(
            or_(
                func.lower(KandidatAsesmen.nama_kandidat).like(pattern),
                func.lower(func.coalesce(KandidatAsesmen.email_kandidat, "")).like(pattern),
                func.lower(func.coalesce(KandidatAsesmen.asal_instansi, "")).like(pattern),
                func.lower(func.coalesce(KandidatAsesmen.jurusan, "")).like(pattern),
            )
        )
    return query


def _batch_verdict_counts_map(batch_ids: List[int]) -> Dict[int, Dict[str, int]]:
    result_map: Dict[int, Dict[str, int]] = {
        b_id: {lbl: 0 for lbl in CLASS_LABELS} for b_id in batch_ids
    }
    if not batch_ids:
        return result_map

    rows = (
        db.session.query(
            KandidatAsesmen.id_batch,
            HasilKlasifikasi.verdict_kesiapan,
            func.count(HasilKlasifikasi.id_hasil),
        )
        .join(HasilKlasifikasi, HasilKlasifikasi.id_asesmen == KandidatAsesmen.id_asesmen)
        .filter(KandidatAsesmen.id_batch.in_(batch_ids))
        .group_by(KandidatAsesmen.id_batch, HasilKlasifikasi.verdict_kesiapan)
        .all()
    )
    for b_id, verdict_lbl, cnt in rows:
        if b_id in result_map and verdict_lbl in result_map[b_id]:
            result_map[b_id][verdict_lbl] = int(cnt)
    return result_map


def _process_and_persist_excel(
    file_bytes: bytes,
    original_filename: str,
    admin_id: int,
    max_bytes: int,
    admin_name: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Menjalankan alur terpadu Validasi -> Klasifikasi Hybrid Naive Bayes -> Bulk Insert Transaksional DB.
    Menggunakan multi-row bulk INSERT agar ribuan baris kandidat (misal 2.975 baris Konsultasi Karir.xlsx)
    tersimpan ke TiDB Cloud / MySQL dalam hitungan milidetik tanpa ribuan round-trip jaringan.
    """
    # 1. Validasi Format & Ukuran Berkas (Flowchart Sistem Node 1)
    NaiveBayesPredictorService.validate_file_format_and_size(
        filename=original_filename,
        file_bytes=file_bytes,
        max_size_bytes=max_bytes,
    )

    # 2. Validasi Struktur Kolom Wajib (Flowchart Sistem Node 2)
    mapped_df, _ = NaiveBayesPredictorService.parse_and_validate_excel(
        file_bytes=file_bytes,
        filename=original_filename,
    )

    # 3. Prapemrosesan KDD & Klasifikasi Hybrid Naive Bayes di memori
    classified_items = NaiveBayesPredictorService.classify_batch_dataframe(mapped_df)
    safe_name = (secure_filename(original_filename) or "unggahan_kandidat.xlsx")[:255]
    now_utc = datetime.now(timezone.utc)
    now_iso = now_utc.isoformat()

    is_sqlite = db.engine.dialect.name == "sqlite"
    kandidat_chunk_size = 50 if is_sqlite else 500
    hasil_chunk_size = 140 if is_sqlite else 600

    try:
        # 4. Buat 1 entitas batch unggahan
        batch = UploadBatch(
            id_admin=admin_id,
            nama_file=safe_name,
            total_baris=len(classified_items),
            status_proses="processing",
            uploaded_at=now_utc,
        )
        db.session.add(batch)
        db.session.flush()
        batch_id = int(batch.id_batch)

        # 5. Multi-row bulk INSERT ke tabel kandidat_asesmen
        kandidat_rows: List[Dict[str, Any]] = []
        for item in classified_items:
            k_data = item["kandidat"]
            kandidat_rows.append(
                {
                    "id_batch": batch_id,
                    "nama_kandidat": k_data["nama_kandidat"],
                    "email_kandidat": k_data["email_kandidat"],
                    "asal_instansi": k_data["asal_instansi"],
                    "jurusan": k_data["jurusan"],
                    "ipk": k_data["ipk"],
                    "skor_m1": k_data["skor_m1"],
                    "skor_m2": k_data["skor_m2"],
                    "skor_m3": k_data["skor_m3"],
                    "skor_m4": k_data["skor_m4"],
                    "skor_m5": k_data["skor_m5"],
                    "skor_m6": k_data["skor_m6"],
                    "skor_m7": k_data["skor_m7"],
                    "skor_m8": k_data["skor_m8"],
                    "skor_m9": k_data["skor_m9"],
                    "work_values": k_data["work_values"],
                    "work_style": k_data["work_style"],
                    "cognitive_style": k_data["cognitive_style"],
                }
            )

        for start_i in range(0, len(kandidat_rows), kandidat_chunk_size):
            chunk = kandidat_rows[start_i : start_i + kandidat_chunk_size]
            db.session.execute(insert(KandidatAsesmen.__table__).values(chunk))

        # Ambil seluruh PK id_asesmen untuk batch ini dalam 1 query terurut
        inserted_ids = [
            int(r[0])
            for r in db.session.query(KandidatAsesmen.id_asesmen)
            .filter(KandidatAsesmen.id_batch == batch_id)
            .order_by(KandidatAsesmen.id_asesmen.asc())
            .all()
        ]

        # 6. Multi-row bulk INSERT ke tabel hasil_klasifikasi
        verdict_counts: Dict[str, int] = {lbl: 0 for lbl in CLASS_LABELS}
        hasil_rows: List[Dict[str, Any]] = []
        for id_asesmen, item in zip(inserted_ids, classified_items):
            c_data = item["klasifikasi"]
            v_lbl = c_data["verdict_kesiapan"]
            if v_lbl in verdict_counts:
                verdict_counts[v_lbl] += 1

            hasil_rows.append(
                {
                    "id_asesmen": id_asesmen,
                    "verdict_kesiapan": v_lbl,
                    "prob_sangat_siap": c_data["prob_sangat_siap"],
                    "prob_siap_industri": c_data["prob_siap_industri"],
                    "prob_hampir_siap": c_data["prob_hampir_siap"],
                    "prob_perlu_persiapan": c_data["prob_perlu_persiapan"],
                    "classified_at": now_utc,
                }
            )

        for start_i in range(0, len(hasil_rows), hasil_chunk_size):
            chunk = hasil_rows[start_i : start_i + hasil_chunk_size]
            db.session.execute(insert(HasilKlasifikasi.__table__).values(chunk))

        batch.status_proses = "completed"
        db.session.commit()

        # 7. Susun pratinjau langsung di memori (0 query tambahan / bebas N+1 lazy load)
        preview_limit = min(len(classified_items), 50)
        preview_records: List[Dict[str, Any]] = []
        for idx in range(preview_limit):
            id_asesmen = inserted_ids[idx]
            k_data = classified_items[idx]["kandidat"]
            c_data = classified_items[idx]["klasifikasi"]
            p_ss = float(c_data["prob_sangat_siap"])
            p_si = float(c_data["prob_siap_industri"])
            p_hs = float(c_data["prob_hampir_siap"])
            p_pp = float(c_data["prob_perlu_persiapan"])
            preview_records.append(
                {
                    "id_asesmen": id_asesmen,
                    "id_batch": batch_id,
                    "nama_kandidat": k_data["nama_kandidat"],
                    "email_kandidat": k_data["email_kandidat"],
                    "asal_instansi": k_data["asal_instansi"],
                    "jurusan": k_data["jurusan"],
                    "ipk": k_data["ipk"],
                    "skor_m1": k_data["skor_m1"],
                    "skor_m2": k_data["skor_m2"],
                    "skor_m3": k_data["skor_m3"],
                    "skor_m4": k_data["skor_m4"],
                    "skor_m5": k_data["skor_m5"],
                    "skor_m6": k_data["skor_m6"],
                    "skor_m7": k_data["skor_m7"],
                    "skor_m8": k_data["skor_m8"],
                    "skor_m9": k_data["skor_m9"],
                    "work_values": k_data["work_values"],
                    "work_style": k_data["work_style"],
                    "cognitive_style": k_data["cognitive_style"],
                    "hasil_klasifikasi": {
                        "id_hasil": None,
                        "id_asesmen": id_asesmen,
                        "verdict_kesiapan": c_data["verdict_kesiapan"],
                        "prob_sangat_siap": p_ss,
                        "prob_siap_industri": p_si,
                        "prob_hampir_siap": p_hs,
                        "prob_perlu_persiapan": p_pp,
                        "confidence": round(max(p_ss, p_si, p_hs, p_pp), 4),
                        "classified_at": now_iso,
                    },
                    "nama_file_batch": safe_name,
                    "uploaded_at": now_iso,
                }
            )

        batch_payload = {
            "id_batch": batch_id,
            "id_admin": admin_id,
            "nama_admin": admin_name,
            "nama_file": safe_name,
            "total_baris": len(classified_items),
            "status_proses": "completed",
            "uploaded_at": now_iso,
            "verdict_counts": verdict_counts,
        }
        return {
            "batch": batch_payload,
            "verdict_counts": verdict_counts,
            "results_preview": preview_records,
            "total_processed": len(inserted_ids),
        }
    except Exception:
        db.session.rollback()
        raise


def create_app(test_config: Optional[Dict[str, Any]] = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
        if str(app.config.get("SQLALCHEMY_DATABASE_URI", "")).startswith("sqlite:"):
            app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True}

    origins_cfg = app.config.get("CORS_ORIGINS", "*")
    origins_val: Any = (
        [o.strip() for o in origins_cfg.split(",") if o.strip()]
        if isinstance(origins_cfg, str) and origins_cfg != "*"
        else "*"
    )
    CORS(
        app,
        resources={r"/api/*": {"origins": origins_val}},
        expose_headers=["Content-Disposition"],
    )

    db.init_app(app)

    with app.app_context():
        NaiveBayesPredictorService.ensure_loaded()
        # Untuk SQLite lokal / pengujian, inisialisasi skema langsung (2 ms).
        # Untuk remote TiDB Cloud / MySQL di Serverless, hindari ~10 query DDL/seed pada setiap cold-start.
        if str(app.config.get("SQLALCHEMY_DATABASE_URI", "")).startswith("sqlite:"):
            db.create_all()
            seed_default_admin()

    # =========================================================================
    # GLOBAL ERROR HANDLERS (Selaras dengan Flowchart Sistem)
    # =========================================================================
    @app.errorhandler(RequestEntityTooLarge)
    def handle_file_too_large(_err: RequestEntityTooLarge):
        max_mb = round(app.config["MAX_CONTENT_LENGTH"] / (1024 * 1024), 1)
        return (
            jsonify(
                {
                    "success": False,
                    "error_type": "FORMAT_OR_SIZE_ERROR",
                    "message": f"Ukuran berkas melebihi batas maksimum yang diizinkan ({max_mb} MB).",
                }
            ),
            413,
        )

    @app.errorhandler(404)
    def handle_not_found(_err: Any):
        return (
            jsonify(
                {
                    "success": False,
                    "error_type": "NOT_FOUND",
                    "message": "Endpoint atau sumber daya yang diminta tidak ditemukan.",
                }
            ),
            404,
        )

    # =========================================================================
    # HEALTH & SYSTEM STATUS
    # =========================================================================
    @app.get("/api/health")
    def health_check():
        metrics = NaiveBayesPredictorService.get_evaluation_metrics()
        dialect = db.engine.dialect.name
        return jsonify(
            {
                "success": True,
                "service": "VINIX7 Career Readiness Naive Bayes API",
                "database_dialect": dialect,
                "model_loaded": True,
                "model_accuracy": metrics.get("evaluation", {}).get("accuracy"),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )

    # =========================================================================
    # USE CASE: LOGIN & LOGOUT ADMIN
    # =========================================================================
    @app.post("/api/auth/login")
    def login_admin():
        payload = request.get_json(silent=True) or {}
        identifier = str(payload.get("email") or payload.get("username") or "").strip().lower()
        password = str(payload.get("password") or "")

        if not identifier or not password:
            return (
                jsonify(
                    {
                        "success": False,
                        "error_type": "LOGIN_ERROR",
                        "message": "Email dan kata sandi wajib diisi.",
                    }
                ),
                400,
            )

        try:
            admin = Admin.query.filter(func.lower(Admin.email) == identifier).first()
            if admin is None and identifier == app.config.get("DEFAULT_ADMIN_EMAIL", "admin@vinix7.id").strip().lower():
                seed_default_admin()
                admin = Admin.query.filter(func.lower(Admin.email) == identifier).first()
        except (OperationalError, ProgrammingError):
            db.session.rollback()
            db.create_all()
            seed_default_admin()
            admin = Admin.query.filter(func.lower(Admin.email) == identifier).first()
        if admin is None or not verify_password(password, admin.password_hash):
            return (
                jsonify(
                    {
                        "success": False,
                        "error_type": "LOGIN_ERROR",
                        "message": "Email atau kata sandi salah. Silakan periksa kembali kredensial Admin Anda.",
                    }
                ),
                401,
            )

        token = create_access_token(admin)
        return jsonify(
            {
                "success": True,
                "message": f"Selamat datang kembali, {admin.nama_lengkap}.",
                "access_token": token,
                "admin": admin.to_dict(),
            }
        )

    @app.get("/api/auth/me")
    @jwt_required
    def get_current_admin():
        return jsonify(
            {
                "success": True,
                "admin": g.current_admin.to_dict(),
            }
        )

    @app.post("/api/auth/logout")
    @jwt_required
    def logout_admin():
        return jsonify(
            {
                "success": True,
                "message": "Sesi administrator berhasil diakhiri.",
            }
        )

    # =========================================================================
    # USE CASE: MELIHAT DASHBOARD STATISTIK & EVALUASI KDD MODEL
    # =========================================================================
    @app.get("/api/dashboard/stats")
    @jwt_required
    def get_dashboard_stats():
        total_batches = db.session.query(func.count(UploadBatch.id_batch)).scalar() or 0
        total_kandidat = db.session.query(func.count(KandidatAsesmen.id_asesmen)).scalar() or 0

        verdict_counts: Dict[str, int] = {lbl: 0 for lbl in CLASS_LABELS}
        v_rows = (
            db.session.query(
                HasilKlasifikasi.verdict_kesiapan,
                func.count(HasilKlasifikasi.id_hasil),
            )
            .group_by(HasilKlasifikasi.verdict_kesiapan)
            .all()
        )
        for v_lbl, cnt in v_rows:
            if v_lbl in verdict_counts:
                verdict_counts[v_lbl] = int(cnt)

        avg_row = db.session.query(
            func.avg(KandidatAsesmen.ipk),
            func.avg(KandidatAsesmen.skor_m1),
            func.avg(KandidatAsesmen.skor_m2),
            func.avg(KandidatAsesmen.skor_m3),
            func.avg(KandidatAsesmen.skor_m4),
            func.avg(KandidatAsesmen.skor_m5),
            func.avg(KandidatAsesmen.skor_m6),
            func.avg(KandidatAsesmen.skor_m7),
            func.avg(KandidatAsesmen.skor_m8),
            func.avg(KandidatAsesmen.skor_m9),
        ).first()

        avg_ipk = round(float(avg_row[0]), 2) if (avg_row and avg_row[0] is not None) else 0.0
        metric_max_scales = {
            "skor_m1": 10.0,
            "skor_m2": 15.0,
            "skor_m3": 10.0,
            "skor_m4": 15.0,
            "skor_m5": 10.0,
            "skor_m6": 10.0,
            "skor_m7": 10.0,
            "skor_m8": 10.0,
            "skor_m9": 10.0,
        }
        metric_averages: List[Dict[str, Any]] = []
        for idx, m_key in enumerate(METRIC_LABELS.keys(), start=1):
            raw_avg = float(avg_row[idx]) if (avg_row and avg_row[idx] is not None) else 0.0
            max_scale = metric_max_scales[m_key]
            pct = round((raw_avg / max_scale) * 100.0, 1) if max_scale > 0 else 0.0
            metric_averages.append(
                {
                    "key": m_key,
                    "label": METRIC_LABELS[m_key],
                    "short_label": m_key.replace("skor_", "").upper(),
                    "average": round(raw_avg, 2),
                    "max_scale": max_scale,
                    "percentage": min(pct, 100.0),
                }
            )

        # Top 6 Instansi / Perguruan Tinggi
        instansi_rows = (
            db.session.query(
                KandidatAsesmen.asal_instansi,
                func.count(KandidatAsesmen.id_asesmen).label("cnt"),
            )
            .filter(KandidatAsesmen.asal_instansi.isnot(None))
            .group_by(KandidatAsesmen.asal_instansi)
            .order_by(func.count(KandidatAsesmen.id_asesmen).desc())
            .limit(6)
            .all()
        )
        top_instansi = [{"instansi": r[0], "jumlah": int(r[1])} for r in instansi_rows if r[0]]

        # Distribusi Gaya Kognitif & Gaya Kerja
        cog_rows = (
            db.session.query(
                KandidatAsesmen.cognitive_style,
                func.count(KandidatAsesmen.id_asesmen),
            )
            .filter(KandidatAsesmen.cognitive_style.isnot(None))
            .group_by(KandidatAsesmen.cognitive_style)
            .all()
        )
        cognitive_dist = [{"style": str(r[0]), "jumlah": int(r[1])} for r in cog_rows if r[0]]

        ws_rows = (
            db.session.query(
                KandidatAsesmen.work_style,
                func.count(KandidatAsesmen.id_asesmen),
            )
            .filter(KandidatAsesmen.work_style.isnot(None))
            .group_by(KandidatAsesmen.work_style)
            .all()
        )
        work_style_dist = [{"style": str(r[0]), "jumlah": int(r[1])} for r in ws_rows if r[0]]

        # 5 Batch Terbaru
        recent_batch_objs = (
            UploadBatch.query.options(joinedload(UploadBatch.admin))
            .order_by(UploadBatch.uploaded_at.desc(), UploadBatch.id_batch.desc())
            .limit(5)
            .all()
        )
        b_counts_map = _batch_verdict_counts_map([b.id_batch for b in recent_batch_objs])
        recent_batches = [
            b.to_dict(verdict_counts=b_counts_map.get(b.id_batch)) for b in recent_batch_objs
        ]

        ready_total = verdict_counts["Sangat Siap"] + verdict_counts["Siap Masuk Industri"]
        readiness_rate = round((ready_total / total_kandidat) * 100.0, 2) if total_kandidat > 0 else 0.0

        verdict_distribution = [
            {
                "verdict": lbl,
                "jumlah": verdict_counts[lbl],
                "persentase": round((verdict_counts[lbl] / total_kandidat) * 100.0, 2)
                if total_kandidat > 0
                else 0.0,
            }
            for lbl in CLASS_LABELS
        ]

        return jsonify(
            {
                "success": True,
                "summary": {
                    "total_batches": int(total_batches),
                    "total_kandidat": int(total_kandidat),
                    "sangat_siap": verdict_counts["Sangat Siap"],
                    "siap_industri": verdict_counts["Siap Masuk Industri"],
                    "hampir_siap": verdict_counts["Hampir Siap"],
                    "perlu_persiapan": verdict_counts["Perlu Persiapan"],
                    "avg_ipk": avg_ipk,
                    "readiness_rate_pct": readiness_rate,
                },
                "verdict_distribution": verdict_distribution,
                "metric_averages": metric_averages,
                "top_instansi": top_instansi,
                "cognitive_style_distribution": cognitive_dist,
                "work_style_distribution": work_style_dist,
                "recent_batches": recent_batches,
                "model_evaluation": NaiveBayesPredictorService.get_evaluation_metrics(),
            }
        )

    @app.get("/api/model/evaluation")
    @jwt_required
    def get_model_evaluation():
        return jsonify(
            {
                "success": True,
                "model_evaluation": NaiveBayesPredictorService.get_evaluation_metrics(),
            }
        )

    # =========================================================================
    # USE CASE: MENGUNGGAH BERKAS EXCEL (VALIDASI + KLASIFIKASI NAIVE BAYES)
    # =========================================================================
    @app.post("/api/batches/upload")
    @jwt_required
    def upload_and_classify_batch():
        if "file" not in request.files:
            return (
                jsonify(
                    {
                        "success": False,
                        "error_type": "FORMAT_OR_SIZE_ERROR",
                        "message": "Berkas Excel belum dipilih. Silakan pilih berkas berformat .xlsx atau .xls.",
                    }
                ),
                400,
            )

        uploaded_file = request.files["file"]
        filename = uploaded_file.filename or ""
        file_bytes = uploaded_file.read()

        try:
            outcome = _process_and_persist_excel(
                file_bytes=file_bytes,
                original_filename=filename,
                admin_id=g.current_admin.id_admin,
                max_bytes=app.config["MAX_CONTENT_LENGTH"],
                admin_name=g.current_admin.nama_lengkap,
            )
            return (
                jsonify(
                    {
                        "success": True,
                        "message": (
                            f"Klasifikasi Naive Bayes berhasil! Sebanyak {outcome['total_processed']} "
                            f"kandidat dari berkas '{outcome['batch']['nama_file']}' telah diproses dan disimpan."
                        ),
                        **outcome,
                    }
                ),
                201,
            )
        except FileValidationError as exc:
            return (
                jsonify(
                    {
                        "success": False,
                        "error_type": exc.error_type,
                        "message": exc.message,
                        "details": exc.details,
                    }
                ),
                400,
            )
        except StructureValidationError as exc:
            return (
                jsonify(
                    {
                        "success": False,
                        "error_type": exc.error_type,
                        "message": exc.message,
                        "missing_columns": exc.missing_columns,
                    }
                ),
                422,
            )
        except Exception as exc:
            return (
                jsonify(
                    {
                        "success": False,
                        "error_type": "INTERNAL_PROCESSING_ERROR",
                        "message": f"Terjadi kesalahan saat memproses klasifikasi batch: {exc}",
                    }
                ),
                500,
            )

    @app.post("/api/batches/demo-sample")
    @jwt_required
    def load_demo_sample_batch():
        """Memuat sampel berkas kandidat VINIX7 (35 kandidat tanpa label) untuk pengujian instan."""
        sample_path = ROOT_DIR / "dataset" / "Sampel_Unggahan_Admin_VINIX7.xlsx"
        if not sample_path.exists():
            return (
                jsonify(
                    {
                        "success": False,
                        "error_type": "SAMPLE_NOT_FOUND",
                        "message": "Berkas sampel pengujian tidak ditemukan di server.",
                    }
                ),
                404,
            )

        outcome = _process_and_persist_excel(
            file_bytes=sample_path.read_bytes(),
            original_filename=sample_path.name,
            admin_id=g.current_admin.id_admin,
            max_bytes=app.config["MAX_CONTENT_LENGTH"],
            admin_name=g.current_admin.nama_lengkap,
        )
        return (
            jsonify(
                {
                    "success": True,
                    "message": (
                        f"Sampel pengujian '{sample_path.name}' ({outcome['total_processed']} kandidat) "
                        "berhasil diklasifikasikan dengan Hybrid Naive Bayes."
                    ),
                    **outcome,
                }
            ),
            201,
        )

    # =========================================================================
    # USE CASE: MENGELOLA DATA HASIL KLASIFIKASI (BATCH & KANDIDAT)
    # =========================================================================
    @app.get("/api/batches")
    @jwt_required
    def list_batches():
        batches = (
            UploadBatch.query.options(joinedload(UploadBatch.admin))
            .order_by(UploadBatch.uploaded_at.desc(), UploadBatch.id_batch.desc())
            .all()
        )
        counts_map = _batch_verdict_counts_map([b.id_batch for b in batches])
        return jsonify(
            {
                "success": True,
                "batches": [b.to_dict(verdict_counts=counts_map.get(b.id_batch)) for b in batches],
            }
        )

    @app.get("/api/batches/<int:id_batch>")
    @jwt_required
    def get_batch_detail(id_batch: int):
        batch = (
            UploadBatch.query.options(joinedload(UploadBatch.admin))
            .filter(UploadBatch.id_batch == id_batch)
            .first()
        )
        if batch is None:
            return (
                jsonify(
                    {
                        "success": False,
                        "error_type": "NOT_FOUND",
                        "message": f"Batch #{id_batch} tidak ditemukan.",
                    }
                ),
                404,
            )
        counts_map = _batch_verdict_counts_map([id_batch])
        return jsonify(
            {
                "success": True,
                "batch": batch.to_dict(verdict_counts=counts_map.get(id_batch)),
            }
        )

    @app.delete("/api/batches/<int:id_batch>")
    @jwt_required
    def delete_batch(id_batch: int):
        batch = db.session.get(UploadBatch, id_batch)
        if batch is None:
            return (
                jsonify(
                    {
                        "success": False,
                        "error_type": "NOT_FOUND",
                        "message": f"Batch #{id_batch} tidak ditemukan.",
                    }
                ),
                404,
            )
        nama_file = batch.nama_file
        total_baris = batch.total_baris
        subq_ids = db.session.query(KandidatAsesmen.id_asesmen).filter(KandidatAsesmen.id_batch == id_batch)
        db.session.execute(
            delete(HasilKlasifikasi.__table__).where(HasilKlasifikasi.id_asesmen.in_(subq_ids))
        )
        db.session.execute(
            delete(KandidatAsesmen.__table__).where(KandidatAsesmen.id_batch == id_batch)
        )
        db.session.delete(batch)
        db.session.commit()
        return jsonify(
            {
                "success": True,
                "message": f"Batch '{nama_file}' beserta {total_baris} data kandidat berhasil dihapus.",
            }
        )

    @app.get("/api/results")
    @jwt_required
    def list_classification_results():
        batch_id = request.args.get("batch_id", type=int)
        verdict = request.args.get("verdict", default="", type=str).strip()
        search = request.args.get("search", default="", type=str).strip()
        page = max(request.args.get("page", default=1, type=int), 1)
        per_page = min(max(request.args.get("per_page", default=15, type=int), 1), 200)

        base_q = (
            db.session.query(KandidatAsesmen)
            .join(HasilKlasifikasi, HasilKlasifikasi.id_asesmen == KandidatAsesmen.id_asesmen)
            .join(UploadBatch, UploadBatch.id_batch == KandidatAsesmen.id_batch)
        )
        filtered_q = _apply_result_filters(base_q, batch_id=batch_id, verdict=verdict, search=search)

        total_items = filtered_q.count()
        total_pages = max((total_items + per_page - 1) // per_page, 1)
        if page > total_pages:
            page = total_pages

        items = (
            filtered_q.options(
                joinedload(KandidatAsesmen.hasil),
                joinedload(KandidatAsesmen.batch),
            )
            .order_by(KandidatAsesmen.id_asesmen.desc())
            .offset((page - 1) * per_page)
            .limit(per_page)
            .all()
        )

        # Hitung distribusi pada konteks batch/search saat ini (tanpa mengunci filter verdict tunggal)
        dist_q = _apply_result_filters(base_q, batch_id=batch_id, verdict=None, search=search)
        dist_rows = (
            dist_q.with_entities(
                HasilKlasifikasi.verdict_kesiapan,
                func.count(HasilKlasifikasi.id_hasil),
            )
            .group_by(HasilKlasifikasi.verdict_kesiapan)
            .all()
        )
        context_counts = {lbl: 0 for lbl in CLASS_LABELS}
        for v_lbl, cnt in dist_rows:
            if v_lbl in context_counts:
                context_counts[v_lbl] = int(cnt)

        return jsonify(
            {
                "success": True,
                "items": [item.to_dict(include_batch=True) for item in items],
                "context_verdict_counts": context_counts,
                "pagination": {
                    "page": page,
                    "per_page": per_page,
                    "total_items": total_items,
                    "total_pages": total_pages,
                },
            }
        )

    @app.get("/api/results/<int:id_asesmen>")
    @jwt_required
    def get_candidate_result_detail(id_asesmen: int):
        kandidat = (
            KandidatAsesmen.query.options(
                joinedload(KandidatAsesmen.hasil),
                joinedload(KandidatAsesmen.batch),
            )
            .filter(KandidatAsesmen.id_asesmen == id_asesmen)
            .first()
        )
        if kandidat is None:
            return (
                jsonify(
                    {
                        "success": False,
                        "error_type": "NOT_FOUND",
                        "message": f"Data kandidat #{id_asesmen} tidak ditemukan.",
                    }
                ),
                404,
            )
        return jsonify(
            {
                "success": True,
                "kandidat": kandidat.to_dict(include_batch=True),
            }
        )

    @app.delete("/api/results/<int:id_asesmen>")
    @jwt_required
    def delete_candidate_result(id_asesmen: int):
        kandidat = db.session.get(KandidatAsesmen, id_asesmen)
        if kandidat is None:
            return (
                jsonify(
                    {
                        "success": False,
                        "error_type": "NOT_FOUND",
                        "message": f"Data kandidat #{id_asesmen} tidak ditemukan.",
                    }
                ),
                404,
            )
        parent_batch = kandidat.batch
        nama = kandidat.nama_kandidat
        db.session.delete(kandidat)
        if parent_batch and parent_batch.total_baris > 0:
            parent_batch.total_baris -= 1
        db.session.commit()
        return jsonify(
            {
                "success": True,
                "message": f"Data asesmen kandidat '{nama}' berhasil dihapus.",
            }
        )

    # =========================================================================
    # USE CASE: «EXTEND» EKSPOR LAPORAN HASIL KLASIFIKASI (.XLSX / .CSV) & TEMPLATE
    # =========================================================================
    @app.get("/api/results/export")
    @jwt_required
    def export_classification_results():
        fmt = request.args.get("format", default="xlsx", type=str).strip().lower()
        batch_id = request.args.get("batch_id", type=int)
        verdict = request.args.get("verdict", default="", type=str).strip()
        search = request.args.get("search", default="", type=str).strip()

        if fmt not in {"xlsx", "csv"}:
            return (
                jsonify(
                    {
                        "success": False,
                        "error_type": "INVALID_EXPORT_FORMAT",
                        "message": "Format ekspor harus berupa 'xlsx' atau 'csv'.",
                    }
                ),
                400,
            )

        base_q = (
            db.session.query(KandidatAsesmen)
            .join(HasilKlasifikasi, HasilKlasifikasi.id_asesmen == KandidatAsesmen.id_asesmen)
            .join(UploadBatch, UploadBatch.id_batch == KandidatAsesmen.id_batch)
        )
        filtered_q = _apply_result_filters(base_q, batch_id=batch_id, verdict=verdict, search=search)
        records = (
            filtered_q.options(
                joinedload(KandidatAsesmen.hasil),
                joinedload(KandidatAsesmen.batch),
            )
            .order_by(KandidatAsesmen.id_asesmen.asc())
            .all()
        )

        summary_parts = []
        if batch_id is not None:
            summary_parts.append(f"Batch #{batch_id}")
        if verdict:
            summary_parts.append(f"Verdict={verdict}")
        if search:
            summary_parts.append(f"Cari='{search}'")
        filter_label = ", ".join(summary_parts) if summary_parts else "Seluruh Kandidat"

        ts_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        batch_suffix = f"_Batch{batch_id}" if batch_id else ""

        if fmt == "csv":
            csv_bytes = build_csv_bytes(records)
            download_name = f"Laporan_Kesiapan_Karir_VINIX7{batch_suffix}_{ts_str}.csv"
            return send_file(
                io.BytesIO(csv_bytes),
                mimetype="text/csv; charset=utf-8",
                as_attachment=True,
                download_name=download_name,
            )

        xlsx_bytes = build_xlsx_bytes(records, filter_summary=filter_label)
        download_name = f"Laporan_Kesiapan_Karir_VINIX7{batch_suffix}_{ts_str}.xlsx"
        return send_file(
            io.BytesIO(xlsx_bytes),
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name=download_name,
        )

    @app.get("/api/template/download")
    def download_upload_template():
        template_path = ROOT_DIR / "dataset" / "Template_Unggahan_Kandidat_VINIX7.xlsx"
        raw_bytes = (
            template_path.read_bytes() if template_path.exists() else build_template_xlsx_bytes()
        )
        return send_file(
            io.BytesIO(raw_bytes),
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name="Template_Unggahan_Kandidat_VINIX7.xlsx",
        )

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    debug_mode = os.getenv("FLASK_DEBUG", "0").strip() in {"1", "true", "yes"}
    app.run(host="0.0.0.0", port=port, debug=debug_mode)
