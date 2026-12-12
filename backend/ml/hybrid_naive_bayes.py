"""
Implementasi Model Hybrid Naive Bayes Classifier (GaussianNB + CategoricalNB Laplace Smoothing)
Sesuai BAB II Landasan Teori (2.4 KDD, 2.5 Naive Bayes, 2.6 Confusion Matrix) & Flowchart Algoritma.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from scipy.special import logsumexp
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.impute import SimpleImputer
from sklearn.naive_bayes import CategoricalNB, GaussianNB
from sklearn.preprocessing import OrdinalEncoder

from backend.ml.schema_mapper import (
    CATEGORICAL_FEATURES,
    CLASS_LABELS,
    NUMERIC_FEATURES,
    PLACEHOLDER_STRINGS,
    WORK_VALUE_TOKENS,
)


class HybridNaiveBayesPipeline(BaseEstimator, ClassifierMixin):
    """
    Pipeline terpadu Prapemrosesan KDD (Cleaning, Imputasi, Encoding) + Hybrid Naive Bayes:
      1. Fitur Numerik Kontinu (IPK, Skor M1..M9) -> Imputasi Median -> GaussianNB(var_smoothing)
      2. Fitur Kategorikal & Multi-Value (Work Style, Cognitive Style, 10 Atomic Work Values)
         -> Imputasi Modus + Ordinal/Binary Encoding -> CategoricalNB(alpha) [Laplace Smoothing]
      3. Penggabungan Joint Log-Likelihood Teorema Bayes:
         log P(Ck | X) ∝ log P(Ck) + sum_num log P_Gauss(xi | Ck) + sum_cat log P_Laplace(xj | Ck)
         dilanjutkan Normalisasi Evidence (Softmax/LogSumExp) menghasilkan probabilitas [0, 1].
    """

    def __init__(self, alpha: float = 1.0, var_smoothing: float = 1e-6) -> None:
        self.alpha = alpha
        self.var_smoothing = var_smoothing

    def _prepare_numeric(self, df: pd.DataFrame, fit: bool = False) -> np.ndarray:
        num_df = pd.DataFrame(index=df.index)
        for col in NUMERIC_FEATURES:
            series = pd.to_numeric(df[col], errors="coerce")
            if col == "ipk":
                series = series.clip(lower=0.0, upper=4.0)
            else:
                series = series.clip(lower=0.0, upper=100.0)
            num_df[col] = series

        if fit:
            self.num_imputer_ = SimpleImputer(strategy="median")
            arr = self.num_imputer_.fit_transform(num_df)
        else:
            arr = self.num_imputer_.transform(num_df)
        return np.asarray(arr, dtype=np.float64)

    def _clean_single_cat(self, s: pd.Series) -> pd.Series:
        def _norm(v: Any) -> Any:
            if v is None or (isinstance(v, float) and pd.isna(v)):
                return np.nan
            txt = str(v).strip().lower()
            if txt in PLACEHOLDER_STRINGS:
                return np.nan
            return txt

        return s.map(_norm)

    def _prepare_categorical(self, df: pd.DataFrame, fit: bool = False) -> np.ndarray:
        single_cols = ["work_style", "cognitive_style"]
        cat_df = pd.DataFrame(index=df.index)
        for col in single_cols:
            cat_df[col] = self._clean_single_cat(df[col])

        if fit:
            self.cat_imputer_ = SimpleImputer(strategy="most_frequent")
            imputed_single = self.cat_imputer_.fit_transform(cat_df)
            self.ord_encoder_ = OrdinalEncoder(
                handle_unknown="use_encoded_value",
                unknown_value=-1,
                dtype=np.int64,
            )
            encoded_single = self.ord_encoder_.fit_transform(imputed_single)
            # Tambahkan 1 kategori cadangan untuk unknown_value (-1 -> kategori terakhir)
            self.single_n_categories_ = [len(cats) + 1 for cats in self.ord_encoder_.categories_]
        else:
            imputed_single = self.cat_imputer_.transform(cat_df)
            encoded_single = self.ord_encoder_.transform(imputed_single).copy()
            for idx, n_cat in enumerate(self.single_n_categories_):
                unknown_mask = encoded_single[:, idx] < 0
                encoded_single[unknown_mask, idx] = n_cat - 1

        # Ekstraksi indikator atomik Work Values (10 fitur diskrit {0, 1})
        wv_series = df["work_values"]
        if fit:
            non_empty = [
                str(v).strip().lower()
                for v in wv_series.dropna()
                if str(v).strip().lower() not in PLACEHOLDER_STRINGS
            ]
            self.default_work_values_ = (
                pd.Series(non_empty).mode().iloc[0] if non_empty else "salary, wlb"
            )

        wv_matrix = np.zeros((len(df), len(WORK_VALUE_TOKENS)), dtype=np.int64)
        for row_idx, raw_val in enumerate(wv_series):
            if raw_val is None or (isinstance(raw_val, float) and pd.isna(raw_val)):
                txt = self.default_work_values_
            else:
                txt = str(raw_val).strip().lower()
                if txt in PLACEHOLDER_STRINGS:
                    txt = self.default_work_values_
            present_tokens = {t.strip() for t in txt.split(",") if t.strip()}
            for tok_idx, tok in enumerate(WORK_VALUE_TOKENS):
                if tok in present_tokens:
                    wv_matrix[row_idx, tok_idx] = 1

        return np.hstack([encoded_single, wv_matrix]).astype(np.int64)

    def fit(self, X: pd.DataFrame, y: Any) -> "HybridNaiveBayesPipeline":
        y_arr = np.asarray([str(lbl).strip() for lbl in y])
        # Pastikan urutan kelas konsisten dengan CLASS_LABELS
        present_classes = [c for c in CLASS_LABELS if c in set(y_arr)]
        for extra in sorted(set(y_arr) - set(present_classes)):
            present_classes.append(extra)
        self.classes_ = np.asarray(present_classes, dtype=object)
        class_to_idx = {c: i for i, c in enumerate(self.classes_)}
        y_idx = np.asarray([class_to_idx[val] for val in y_arr], dtype=np.int64)

        X_num = self._prepare_numeric(X, fit=True)
        X_cat = self._prepare_categorical(X, fit=True)

        self.gaussian_nb_ = GaussianNB(var_smoothing=self.var_smoothing)
        self.gaussian_nb_.fit(X_num, y_idx)

        min_cats = self.single_n_categories_ + [2] * len(WORK_VALUE_TOKENS)
        self.categorical_nb_ = CategoricalNB(alpha=self.alpha, min_categories=min_cats)
        self.categorical_nb_.fit(X_cat, y_idx)

        # Log prior kelas log P(Ck)
        self.class_log_prior_ = np.log(np.asarray(self.gaussian_nb_.class_prior_, dtype=np.float64))
        return self

    def predict_log_proba(self, X: pd.DataFrame) -> np.ndarray:
        X_num = self._prepare_numeric(X, fit=False)
        X_cat = self._prepare_categorical(X, fit=False)

        # jll_num = log P(Ck) + sum_i log P_Gauss(x_i | Ck)
        jll_num = self.gaussian_nb_._joint_log_likelihood(X_num)
        # jll_cat = log P(Ck) + sum_j log P_Laplace(x_j | Ck)
        jll_cat = self.categorical_nb_._joint_log_likelihood(X_cat)

        # Kurangi satu kali class_log_prior_ agar log P(Ck) tidak terhitung ganda
        joint_log_likelihood = jll_num + jll_cat - self.class_log_prior_

        # Normalisasi Evidence: log P(X) = logsumexp_k(joint_log_likelihood)
        log_prob_x = logsumexp(joint_log_likelihood, axis=1, keepdims=True)
        return joint_log_likelihood - log_prob_x

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        return np.exp(self.predict_log_proba(X))

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        probs = self.predict_proba(X)
        best_idx = np.argmax(probs, axis=1)
        return self.classes_[best_idx]

    def get_clean_imputed_records(self, raw_mapped_df: pd.DataFrame) -> List[Dict[str, Any]]:
        """
        Menghasilkan nilai fitur yang sudah dibersihkan/diimputasi untuk disimpan ke tabel kandidat_asesmen.
        """
        X_num = self._prepare_numeric(raw_mapped_df, fit=False)
        single_cols = ["work_style", "cognitive_style"]
        cat_df = pd.DataFrame(index=raw_mapped_df.index)
        for col in single_cols:
            cat_df[col] = self._clean_single_cat(raw_mapped_df[col])
        imputed_single = self.cat_imputer_.transform(cat_df)

        records: List[Dict[str, Any]] = []
        for idx in range(len(raw_mapped_df)):
            raw_wv = raw_mapped_df["work_values"].iloc[idx]
            if raw_wv is None or (isinstance(raw_wv, float) and pd.isna(raw_wv)):
                wv_clean = self.default_work_values_
            else:
                txt = str(raw_wv).strip().lower()
                wv_clean = (
                    self.default_work_values_
                    if txt in PLACEHOLDER_STRINGS
                    else ", ".join(sorted({t.strip() for t in txt.split(",") if t.strip()}))[:100]
                )
            row_dict: Dict[str, Any] = {
                "ipk": round(float(X_num[idx, 0]), 2),
                "skor_m1": round(float(X_num[idx, 1]), 2),
                "skor_m2": round(float(X_num[idx, 2]), 2),
                "skor_m3": round(float(X_num[idx, 3]), 2),
                "skor_m4": round(float(X_num[idx, 4]), 2),
                "skor_m5": round(float(X_num[idx, 5]), 2),
                "skor_m6": round(float(X_num[idx, 6]), 2),
                "skor_m7": round(float(X_num[idx, 7]), 2),
                "skor_m8": round(float(X_num[idx, 8]), 2),
                "skor_m9": round(float(X_num[idx, 9]), 2),
                "work_values": wv_clean,
                "work_style": str(imputed_single[idx, 0]),
                "cognitive_style": str(imputed_single[idx, 1]),
            }
            records.append(row_dict)
        return records
