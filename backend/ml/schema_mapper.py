"""
Pemetaan fleksibel & validasi struktur kolom berkas Excel (VINIX7 Platform & Skema ERD).
Mendukung format asli ekspor platform PT Vinix Seven Aurum ('Konsultasi Karir.xlsx')
maupun format template ringkas sesuai nama atribut ERD.
"""

from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional, Tuple

# Urutan kelas target resmi (sesuai ERD & Flowchart Algoritma Naive Bayes)
CLASS_LABELS: List[str] = [
    "Sangat Siap",
    "Siap Masuk Industri",
    "Hampir Siap",
    "Perlu Persiapan",
]

# Fitur numerik kontinu (diproses oleh GaussianNB)
NUMERIC_FEATURES: List[str] = [
    "ipk",
    "skor_m1",
    "skor_m2",
    "skor_m3",
    "skor_m4",
    "skor_m5",
    "skor_m6",
    "skor_m7",
    "skor_m8",
    "skor_m9",
]

# Fitur kategorikal utama di ERD
CATEGORICAL_FEATURES: List[str] = [
    "work_values",
    "work_style",
    "cognitive_style",
]

# Token nilai kerja atomik pada platform asesmen VINIX7
WORK_VALUE_TOKENS: List[str] = [
    "creative",
    "flex",
    "growth",
    "impact",
    "learning",
    "prestige",
    "salary",
    "stability",
    "team",
    "wlb",
]

# Label deskriptif dimensi M1-M9 untuk UI & Laporan
METRIC_LABELS: Dict[str, str] = {
    "skor_m1": "Skor M1 (Background)",
    "skor_m2": "Skor M2 (Skills)",
    "skor_m3": "Skor M3 (Industry)",
    "skor_m4": "Skor M4 (Interest)",
    "skor_m5": "Skor M5 (Compass)",
    "skor_m6": "Skor M6 (Company)",
    "skor_m7": "Skor M7 (Branding)",
    "skor_m8": "Skor M8 (Ambisi)",
    "skor_m9": "Skor M9 (Resiliensi)",
}

# Alias nama kolom yang diterima saat validasi struktur berkas Excel
COLUMN_ALIASES: Dict[str, List[str]] = {
    "nama_kandidat": ["nama lengkap", "nama kandidat", "nama_kandidat", "nama", "full name", "peserta"],
    "email_kandidat": ["email kandidat", "email_kandidat", "email", "alamat email"],
    "asal_instansi": ["perguruan tinggi", "asal instansi", "asal_instansi", "universitas", "kampus", "instansi"],
    "jurusan": ["program studi", "jurusan", "prodi", "departemen"],
    "ipk": ["ipk", "gpa", "indeks prestasi", "indeks prestasi kumulatif"],
    "skor_m1": ["skor m1 (background)", "skor_m1", "skor m1", "m1 (background)", "m1"],
    "skor_m2": ["skor m2 (skills)", "skor_m2", "skor m2", "m2 (skills)", "m2"],
    "skor_m3": ["skor m3 (industry)", "skor_m3", "skor m3", "m3 (industry)", "m3"],
    "skor_m4": ["skor m4 (interest)", "skor_m4", "skor m4", "m4 (interest)", "m4"],
    "skor_m5": ["skor m5 (compass)", "skor_m5", "skor m5", "m5 (compass)", "m5"],
    "skor_m6": ["skor m6 (company)", "skor_m6", "skor m6", "m6 (company)", "m6"],
    "skor_m7": ["skor m7 (branding)", "skor_m7", "skor m7", "m7 (branding)", "m7"],
    "skor_m8": ["skor m8 (ambisi)", "skor_m8", "skor m8", "m8 (ambisi)", "m8"],
    "skor_m9": ["skor m9 (resiliensi)", "skor_m9", "skor m9", "m9 (resiliensi)", "m9"],
    "work_values": ["work values", "work_values", "nilai kerja"],
    "work_style": ["work style", "work_style", "gaya kerja"],
    "cognitive_style": ["cognitive style", "cognitive_style", "gaya kognitif"],
    "verdict_kesiapan": ["verdict kesiapan", "verdict_kesiapan", "tingkat kesiapan", "label", "verdict"],
}

# Kolom header yang wajib ada di berkas Excel unggahan Admin (sesuai Flowchart Sistem)
REQUIRED_UPLOAD_CANONICAL_COLS: List[str] = [
    "nama_kandidat",
    "skor_m1",
    "skor_m2",
    "skor_m3",
    "skor_m4",
    "skor_m5",
    "skor_m6",
    "skor_m7",
    "skor_m8",
    "skor_m9",
    "work_values",
    "work_style",
    "cognitive_style",
]

PLACEHOLDER_STRINGS = {"", "-", ".", "_", "0", "nan", "none", "null", "n/a", "tidak ada"}


def _norm_header(col: str) -> str:
    return re.sub(r"\s+", " ", str(col).strip().lower())


def map_dataframe_columns(df: Any, require_target: bool = False) -> Tuple[Any, List[str]]:
    """
    Memetakan kolom DataFrame Excel ke nama atribut kanonik ERD dan mengecek kelengkapan kolom wajib.
    Mengembalikan (mapped_df, missing_human_readable_columns).
    """
    import pandas as pd

    norm_to_actual: Dict[str, str] = {_norm_header(c): c for c in df.columns}
    selected_map: Dict[str, str] = {}

    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in norm_to_actual:
                selected_map[canonical] = norm_to_actual[alias]
                break

    required = list(REQUIRED_UPLOAD_CANONICAL_COLS)
    if require_target:
        required.append("verdict_kesiapan")

    human_names = {
        "nama_kandidat": "Nama Lengkap / nama_kandidat",
        "skor_m1": "Skor M1 (Background)",
        "skor_m2": "Skor M2 (Skills)",
        "skor_m3": "Skor M3 (Industry)",
        "skor_m4": "Skor M4 (Interest)",
        "skor_m5": "Skor M5 (Compass)",
        "skor_m6": "Skor M6 (Company)",
        "skor_m7": "Skor M7 (Branding)",
        "skor_m8": "Skor M8 (Ambisi)",
        "skor_m9": "Skor M9 (Resiliensi)",
        "work_values": "Work Values",
        "work_style": "Work Style",
        "cognitive_style": "Cognitive Style",
        "verdict_kesiapan": "Verdict Kesiapan",
    }

    missing = [human_names.get(col, col) for col in required if col not in selected_map]
    if missing:
        return pd.DataFrame(), missing

    out = pd.DataFrame(index=df.index)
    all_fields = [
        "nama_kandidat",
        "email_kandidat",
        "asal_instansi",
        "jurusan",
        "ipk",
        *NUMERIC_FEATURES[1:],
        *CATEGORICAL_FEATURES,
    ]
    if require_target or "verdict_kesiapan" in selected_map:
        all_fields.append("verdict_kesiapan")

    for field in all_fields:
        if field in selected_map:
            out[field] = df[selected_map[field]]
        else:
            out[field] = None

    return out, []


def clean_optional_text(val: object, max_len: int = 100) -> Optional[str]:
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return None
    s = re.sub(r"\s+", " ", str(val)).strip()
    if s.lower() in PLACEHOLDER_STRINGS:
        return None
    return s[:max_len]


def clean_required_name(val: object, fallback_idx: int) -> str:
    cleaned = clean_optional_text(val, max_len=100)
    if not cleaned:
        return f"Kandidat #{fallback_idx}"
    return cleaned


def extract_email_if_present(nama_raw: object, email_raw: object) -> Optional[str]:
    email_clean = clean_optional_text(email_raw, max_len=100)
    if email_clean and "@" in email_clean:
        return email_clean.lower()
    if nama_raw is not None:
        s = str(nama_raw).strip()
        if "@" in s and " " not in s:
            return s[:100].lower()
    return None


def canonicalize_work_values(val: object) -> Optional[str]:
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return None
    raw = str(val).strip().lower()
    if raw in PLACEHOLDER_STRINGS:
        return None
    tokens = sorted({t.strip() for t in raw.split(",") if t.strip()})
    if not tokens:
        return None
    return ", ".join(tokens)[:100]
