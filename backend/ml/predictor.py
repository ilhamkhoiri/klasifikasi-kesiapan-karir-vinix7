"""
Modul Layanan Inferensi & Validasi Berkas Excel untuk REST API Flask.
Mengimplementasikan alur Flowchart Sistem & Flowchart Algoritma Naive Bayes:
  1. Validasi Format (.xlsx / .xls) & Ukuran Berkas
  2. Validasi Struktur Kolom Wajib (Identitas, Skor M1-M9, Atribut Pendukung)
  3. Prapemrosesan Data Baru (Cleaning, Imputasi & Encoding sesuai Pipeline KDD)
  4. Perhitungan Probabilitas Posterior P(Ck|X) & Penetapan Verdict Kesiapan (argmax)
"""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import joblib
import numpy as np
import pandas as pd

from backend.ml.hybrid_naive_bayes import HybridNaiveBayesPipeline
from backend.ml.schema_mapper import (
    CATEGORICAL_FEATURES,
    CLASS_LABELS,
    NUMERIC_FEATURES,
    clean_optional_text,
    clean_required_name,
    extract_email_if_present,
    map_dataframe_columns,
)
from backend.ml.train_kdd_pipeline import METRICS_PATH, MODEL_PATH, train_and_export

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
    """Singleton pemuat model Hybrid Naive Bayes terlatih (.joblib) & metrik evaluasi KDD."""

    _model: Optional[HybridNaiveBayesPipeline] = None
    _metrics: Optional[Dict[str, Any]] = None

    @classmethod
    def ensure_loaded(cls, force_reload: bool = False) -> HybridNaiveBayesPipeline:
        if cls._model is None or force_reload:
            if not MODEL_PATH.exists() or not METRICS_PATH.exists():
                train_and_export()
            cls._model = joblib.load(MODEL_PATH)
            if METRICS_PATH.exists():
                cls._metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
        return cls._model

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
    def parse_and_validate_excel(cls, file_bytes: bytes, filename: str) -> Tuple[pd.DataFrame, List[str]]:
        try:
            df_raw = pd.read_excel(io.BytesIO(file_bytes))
        except Exception as exc:
            raise FileValidationError(
                f"Berkas '{filename}' rusak atau bukan berkas Microsoft Excel (.xlsx/.xls) yang valid.",
                error_type="FORMAT_OR_SIZE_ERROR",
                details={"parse_error": str(exc)},
            ) from exc

        # Hapus baris yang seluruh selnya kosong
        df_non_empty = df_raw.dropna(how="all").reset_index(drop=True)
        if df_non_empty.empty:
            raise StructureValidationError(
                "Berkas Excel tidak memiliki baris data kandidat untuk diproses.",
                missing_columns=[],
            )

        mapped_df, missing_cols = map_dataframe_columns(df_non_empty, require_target=False)
        if missing_cols:
            raise StructureValidationError(
                "Struktur kolom wajib tidak lengkap. Pastikan berkas memuat kolom Identitas, Skor M1–M9, dan Atribut Pendukung.",
                missing_columns=missing_cols,
            )

        # Pastikan kolom skor M1..M9 tidak seluruhnya berisi teks non-numerik
        invalid_score_cols: List[str] = []
        for m_col in NUMERIC_FEATURES[1:]:
            parsed_num = pd.to_numeric(mapped_df[m_col], errors="coerce")
            if parsed_num.notna().sum() == 0:
                invalid_score_cols.append(m_col.upper())

        if invalid_score_cols:
            raise StructureValidationError(
                f"Kolom skor asesmen berikut tidak mengandung nilai numerik yang valid: {', '.join(invalid_score_cols)}.",
                missing_columns=invalid_score_cols,
            )

        return mapped_df, list(df_raw.columns.astype(str))

    @classmethod
    def classify_batch_dataframe(cls, mapped_df: pd.DataFrame) -> List[Dict[str, Any]]:
        """
        Menjalankan prapemrosesan KDD & inferensi probabilitas posterior Hybrid Naive Bayes
        secara vektorisasi penuh pada seluruh baris kandidat dalam satu batch.
        """
        model = cls.ensure_loaded()
        feature_cols = NUMERIC_FEATURES + CATEGORICAL_FEATURES
        X_batch = mapped_df[feature_cols].copy()

        # Nilai fitur bersih & terimputasi untuk disimpan di tabel kandidat_asesmen
        clean_feature_rows = model.get_clean_imputed_records(mapped_df)

        # Matriks probabilitas posterior P(Ck | X) ukuran (N, 4)
        proba_matrix = model.predict_proba(X_batch)
        classes_list = [str(c) for c in model.classes_]
        class_idx_map = {c: idx for idx, c in enumerate(classes_list)}

        results: List[Dict[str, Any]] = []
        for i in range(len(mapped_df)):
            raw_row = mapped_df.iloc[i]
            clean_feats = clean_feature_rows[i]

            nama_kandidat = clean_required_name(raw_row.get("nama_kandidat"), fallback_idx=i + 1)
            email_kandidat = extract_email_if_present(raw_row.get("nama_kandidat"), raw_row.get("email_kandidat"))
            asal_instansi = clean_optional_text(raw_row.get("asal_instansi"), max_len=150)
            jurusan = clean_optional_text(raw_row.get("jurusan"), max_len=100)

            row_probs = proba_matrix[i]
            best_idx = int(np.argmax(row_probs))
            verdict = classes_list[best_idx]

            # Format probabilitas ke skala [0.0000, 1.0000] sesuai DECIMAL(5,4) ERD
            p_map: Dict[str, float] = {}
            for lbl in CLASS_LABELS:
                if lbl in class_idx_map:
                    p_map[lbl] = round(float(np.clip(row_probs[class_idx_map[lbl]], 0.0, 1.0)), 4)
                else:
                    p_map[lbl] = 0.0

            # Koreksi selisih pembulatan 0.0001 pada kelas pemenang agar jumlah tepat 1.0000
            residual = round(1.0 - sum(p_map.values()), 4)
            if abs(residual) <= 0.0005 and verdict in p_map:
                p_map[verdict] = round(float(np.clip(p_map[verdict] + residual, 0.0, 1.0)), 4)

            results.append(
                {
                    "kandidat": {
                        "nama_kandidat": nama_kandidat,
                        "email_kandidat": email_kandidat,
                        "asal_instansi": asal_instansi,
                        "jurusan": jurusan,
                        **clean_feats,
                    },
                    "klasifikasi": {
                        "verdict_kesiapan": verdict,
                        "prob_sangat_siap": p_map["Sangat Siap"],
                        "prob_siap_industri": p_map["Siap Masuk Industri"],
                        "prob_hampir_siap": p_map["Hampir Siap"],
                        "prob_perlu_persiapan": p_map["Perlu Persiapan"],
                    },
                }
            )

        return results
