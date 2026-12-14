"""
Modul Layanan Inferensi & Validasi Berkas Excel untuk REST API Flask.
Menggunakan mesin inferensi ringan Pure-Python + OpenPyXL yang membaca parameter
model Hybrid Naive Bayes terlatih (`model_params.json`) hasil pipeline KDD Scikit-Learn,
sehingga berjalan ultra-cepat di lokal maupun di Vercel Serverless (< 20 MB).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from backend.ml.lightweight_inference import (
    METRICS_PATH,
    PARAMS_PATH,
    classify_canonical_rows_lightweight,
    parse_xlsx_to_canonical_rows,
)

ALLOWED_EXTENSIONS = {".xlsx", ".xls"}


class FileValidationError(ValueError):
    """Kesalahan validasi format ekstensi atau ukuran berkas unggahan."""

    def __init__(self, message: str, error_type: str = "FORMAT_OR_SIZE_ERROR", details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.error_type = error_type
        self.details = details or {}


class StructureValidationError(ValueError):
    """Kesalahan validasi kelengkapan struktur kolom wajib pada berkas Excel."""

    def __init__(self, message: str, missing_columns: Optional[List[str]] = None):
        super().__init__(message)
        self.message = message
        self.error_type = "COLUMN_STRUCTURE_ERROR"
        self.missing_columns = missing_columns or []


class NaiveBayesPredictorService:
    """Singleton pemuat parameter model Hybrid Naive Bayes terlatih & metrik evaluasi KDD."""

    _params: Optional[Dict[str, Any]] = None
    _metrics: Optional[Dict[str, Any]] = None

    @classmethod
    def ensure_loaded(cls, force_reload: bool = False) -> Dict[str, Any]:
        if cls._params is None or force_reload:
            if not PARAMS_PATH.exists():
                raise FileNotFoundError(
                    f"Artefak parameter model tidak ditemukan: {PARAMS_PATH}. "
                    "Jalankan 'python -m backend.ml.train_kdd_pipeline' untuk membuatnya."
                )
            cls._params = json.loads(PARAMS_PATH.read_text(encoding="utf-8"))
            if METRICS_PATH.exists():
                cls._metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
        return cls._params

    @classmethod
    def get_evaluation_metrics(cls) -> Dict[str, Any]:
        cls.ensure_loaded()
        if cls._metrics is None and METRICS_PATH.exists():
            cls._metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
        return cls._metrics or {}

    @classmethod
    def validate_file_format_and_size(cls, filename: str, file_bytes: bytes, max_size_bytes: int) -> None:
        if not filename or not filename.strip():
            raise FileValidationError("Nama berkas tidak valid atau kosong.")

        ext = Path(filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise FileValidationError(
                f"Format berkas '{ext or 'tanpa ekstensi'}' tidak didukung. Harap unggah berkas Excel berformat .xlsx atau .xls.",
                error_type="FORMAT_OR_SIZE_ERROR",
                details={"allowed_extensions": sorted(ALLOWED_EXTENSIONS), "received_extension": ext},
            )

        size = len(file_bytes)
        if size == 0:
            raise FileValidationError(
                "Berkas Excel yang diunggah kosong (0 byte).",
                error_type="FORMAT_OR_SIZE_ERROR",
            )

        if size > max_size_bytes:
            max_mb = round(max_size_bytes / (1024 * 1024), 1)
            actual_mb = round(size / (1024 * 1024), 2)
            raise FileValidationError(
                f"Ukuran berkas ({actual_mb} MB) melebihi batas maksimum yang diizinkan ({max_mb} MB).",
                error_type="FORMAT_OR_SIZE_ERROR",
                details={"max_size_mb": max_mb, "actual_size_mb": actual_mb},
            )

    @classmethod
    def parse_and_validate_excel(cls, file_bytes: bytes, filename: str) -> Tuple[List[Dict[str, Any]], List[str]]:
        try:
            rows, raw_headers, missing_cols, invalid_score_cols = parse_xlsx_to_canonical_rows(file_bytes)
        except Exception as exc:
            raise FileValidationError(
                f"Berkas '{filename}' rusak atau bukan berkas Microsoft Excel (.xlsx) yang valid.",
                error_type="FORMAT_OR_SIZE_ERROR",
                details={"parse_error": str(exc)},
            ) from exc

        if missing_cols:
            raise StructureValidationError(
                "Struktur kolom wajib tidak lengkap. Pastikan berkas memuat kolom Identitas, Skor M1–M9, dan Atribut Pendukung.",
                missing_columns=missing_cols,
            )

        if not rows:
            raise StructureValidationError(
                "Berkas Excel tidak memiliki baris data kandidat untuk diproses.",
                missing_columns=[],
            )

        if invalid_score_cols:
            raise StructureValidationError(
                f"Kolom skor asesmen berikut tidak mengandung nilai numerik yang valid: {', '.join(invalid_score_cols)}.",
                missing_columns=invalid_score_cols,
            )

        return rows, raw_headers

    @classmethod
    def classify_batch_dataframe(cls, canonical_rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Menjalankan prapemrosesan KDD & inferensi probabilitas posterior Hybrid Naive Bayes
        pada seluruh baris kandidat dalam satu batch.
        """
        params = cls.ensure_loaded()
        return classify_canonical_rows_lightweight(canonical_rows, params)
