"""
Mesin Inferensi Ringan Pure-Python + OpenPyXL untuk Vercel Serverless (< 20 MB).
Membaca parameter model terlatih hasil KDD Scikit-Learn (`model_params.json`)
sehingga menghasilkan probabilitas posterior P(Ck | X) yang identik 100% dengan
`naive_bayes_model.joblib` tanpa perlu menginstal pandas/numpy/scipy/scikit-learn di runtime Vercel.
"""

from __future__ import annotations

import io
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from openpyxl import load_workbook

from backend.ml.schema_mapper import (
    CATEGORICAL_FEATURES,
    CLASS_LABELS,
    COLUMN_ALIASES,
    NUMERIC_FEATURES,
    PLACEHOLDER_STRINGS,
    REQUIRED_UPLOAD_CANONICAL_COLS,
    WORK_VALUE_TOKENS,
    _norm_header,
    clean_optional_text,
    clean_required_name,
    extract_email_if_present,
)

ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
PARAMS_PATH = ARTIFACTS_DIR / "model_params.json"
METRICS_PATH = ARTIFACTS_DIR / "evaluation_metrics.json"

HUMAN_COL_NAMES: Dict[str, str] = {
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
}


def _to_float_or_none(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        return None if math.isnan(float(val)) else float(val)
    s = str(val).strip().replace(",", ".")
    if not s or s.lower() in PLACEHOLDER_STRINGS:
        return None
    try:
        v = float(s)
        return None if math.isnan(v) else v
    except ValueError:
        return None


def parse_xlsx_to_canonical_rows(file_bytes: bytes) -> Tuple[List[Dict[str, Any]], List[str], List[str], List[str]]:
    """
    Membaca berkas .xlsx memakai openpyxl (tanpa pandas) dan memetakan ke kolom kanonik ERD.
    Mengembalikan: (rows, raw_headers, missing_columns, invalid_numeric_columns).
    """
    wb = load_workbook(io.BytesIO(file_bytes), data_only=True, read_only=True)
    ws = wb.active
    raw_iter = ws.iter_rows(values_only=True)
    try:
        header_tuple = next(raw_iter)
    except StopIteration:
        wb.close()
        return [], [], [], []

    raw_headers = [str(c).strip() if c is not None else "" for c in header_tuple]
    norm_to_idx: Dict[str, int] = {}
    for idx, h in enumerate(raw_headers):
        nh = _norm_header(h)
        if nh and nh not in norm_to_idx:
            norm_to_idx[nh] = idx

    selected_idx: Dict[str, int] = {}
    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in norm_to_idx:
                selected_idx[canonical] = norm_to_idx[alias]
                break

    missing_cols = [
        HUMAN_COL_NAMES.get(col, col)
        for col in REQUIRED_UPLOAD_CANONICAL_COLS
        if col not in selected_idx
    ]
    if missing_cols:
        wb.close()
        return [], raw_headers, missing_cols, []

    all_fields = [
        "nama_kandidat",
        "email_kandidat",
        "asal_instansi",
        "jurusan",
        "ipk",
        *NUMERIC_FEATURES[1:],
        *CATEGORICAL_FEATURES,
    ]

    rows: List[Dict[str, Any]] = []
    valid_score_counts = {col: 0 for col in NUMERIC_FEATURES[1:]}

    for row_vals in raw_iter:
        if row_vals is None or all(v is None or str(v).strip() == "" for v in row_vals):
            continue
        rec: Dict[str, Any] = {}
        for field in all_fields:
            col_i = selected_idx.get(field)
            val = row_vals[col_i] if (col_i is not None and col_i < len(row_vals)) else None
            rec[field] = val
            if field in valid_score_counts and _to_float_or_none(val) is not None:
                valid_score_counts[field] += 1
        rows.append(rec)

    wb.close()

    if not rows:
        return [], raw_headers, [], []

    invalid_score_cols = [col.upper() for col, cnt in valid_score_counts.items() if cnt == 0]
    return rows, raw_headers, [], invalid_score_cols


def classify_canonical_rows_lightweight(
    rows: List[Dict[str, Any]],
    params: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """
    Menjalankan prapemrosesan KDD (clipping, imputasi median/modus, encoding kategori & work values)
    serta perhitungan Teorema Bayes eksak menggunakan parameter model terlatih `model_params.json`.
    """
    classes: List[str] = params["classes"]
    n_classes = len(classes)
    class_idx_map = {c: idx for idx, c in enumerate(classes)}

    class_log_prior: List[float] = params["class_log_prior"]
    num_medians: List[float] = params["num_medians"]
    g_theta: List[List[float]] = params["gaussian_theta"]
    g_var: List[List[float]] = params["gaussian_var"]
    cat_modes: List[str] = params["cat_modes"]
    ord_categories: List[List[str]] = params["ord_categories"]
    single_n_cats: List[int] = params["single_n_categories"]
    default_wv: str = params["default_work_values"]
    cat_log_prob: List[List[List[float]]] = params["cat_feature_log_prob"]

    ord_maps = [{cat: i for i, cat in enumerate(cats)} for cats in ord_categories]
    log_2pi = math.log(2.0 * math.pi)

    results: List[Dict[str, Any]] = []
    for row_idx, raw_row in enumerate(rows):
        # 1. Fitur numerik (ipk, skor_m1..skor_m9) -> clip + median imputation
        x_num: List[float] = []
        for f_idx, col in enumerate(NUMERIC_FEATURES):
            v = _to_float_or_none(raw_row.get(col))
            if v is None:
                v = num_medians[f_idx]
            else:
                upper = 4.0 if col == "ipk" else 100.0
                v = max(0.0, min(upper, v))
            x_num.append(v)

        # 2. Fitur kategorikal tunggal (work_style, cognitive_style) -> mode imputation + ordinal index
        clean_single: List[str] = []
        encoded_cat: List[int] = []
        for s_idx, col in enumerate(["work_style", "cognitive_style"]):
            raw_v = raw_row.get(col)
            txt = "" if raw_v is None else str(raw_v).strip().lower()
            if not txt or txt in PLACEHOLDER_STRINGS:
                txt = cat_modes[s_idx]
            clean_single.append(txt)
            code = ord_maps[s_idx].get(txt, single_n_cats[s_idx] - 1)
            encoded_cat.append(code)

        # 3. Fitur multi-label Work Values -> 10 indikator biner {0, 1}
        raw_wv = raw_row.get("work_values")
        wv_txt = "" if raw_wv is None else str(raw_wv).strip().lower()
        if not wv_txt or wv_txt in PLACEHOLDER_STRINGS:
            wv_txt = default_wv
            wv_clean = default_wv
        else:
            tokens_sorted = sorted({t.strip() for t in wv_txt.split(",") if t.strip()})
            wv_clean = ", ".join(tokens_sorted)[:100] if tokens_sorted else default_wv

        present_tokens = {t.strip() for t in wv_txt.split(",") if t.strip()}
        for tok in WORK_VALUE_TOKENS:
            encoded_cat.append(1 if tok in present_tokens else 0)

        # 4. Hitung Joint Log-Likelihood Hybrid Naive Bayes untuk 4 kelas
        jll: List[float] = []
        for k in range(n_classes):
            ll_num = 0.0
            for i in range(len(NUMERIC_FEATURES)):
                var_ki = g_var[k][i]
                diff = x_num[i] - g_theta[k][i]
                ll_num += -0.5 * (log_2pi + math.log(var_ki) + (diff * diff) / var_ki)

            ll_cat = 0.0
            for j, cat_val in enumerate(encoded_cat):
                ll_cat += cat_log_prob[j][k][cat_val]

            jll.append(class_log_prior[k] + ll_num + ll_cat)

        # 5. Normalisasi LogSumExp -> Probabilitas Posterior P(Ck | X)
        max_jll = max(jll)
        log_prob_x = max_jll + math.log(sum(math.exp(v - max_jll) for v in jll))
        probs = [math.exp(v - log_prob_x) for v in jll]

        best_idx = max(range(n_classes), key=lambda idx: probs[idx])
        verdict = classes[best_idx]

        p_map: Dict[str, float] = {}
        for lbl in CLASS_LABELS:
            if lbl in class_idx_map:
                val = max(0.0, min(1.0, probs[class_idx_map[lbl]]))
                p_map[lbl] = round(val, 4)
            else:
                p_map[lbl] = 0.0

        residual = round(1.0 - sum(p_map.values()), 4)
        if abs(residual) <= 0.0005 and verdict in p_map:
            p_map[verdict] = round(max(0.0, min(1.0, p_map[verdict] + residual)), 4)

        nama_kandidat = clean_required_name(raw_row.get("nama_kandidat"), fallback_idx=row_idx + 1)
        email_kandidat = extract_email_if_present(raw_row.get("nama_kandidat"), raw_row.get("email_kandidat"))
        asal_instansi = clean_optional_text(raw_row.get("asal_instansi"), max_len=150)
        jurusan = clean_optional_text(raw_row.get("jurusan"), max_len=100)

        results.append(
            {
                "kandidat": {
                    "nama_kandidat": nama_kandidat,
                    "email_kandidat": email_kandidat,
                    "asal_instansi": asal_instansi,
                    "jurusan": jurusan,
                    "ipk": round(x_num[0], 2),
                    "skor_m1": round(x_num[1], 2),
                    "skor_m2": round(x_num[2], 2),
                    "skor_m3": round(x_num[3], 2),
                    "skor_m4": round(x_num[4], 2),
                    "skor_m5": round(x_num[5], 2),
                    "skor_m6": round(x_num[6], 2),
                    "skor_m7": round(x_num[7], 2),
                    "skor_m8": round(x_num[8], 2),
                    "skor_m9": round(x_num[9], 2),
                    "work_values": wv_clean,
                    "work_style": clean_single[0],
                    "cognitive_style": clean_single[1],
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
