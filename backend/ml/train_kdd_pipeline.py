"""
Skrip Eksekusi 5 Tahapan Knowledge Discovery in Databases (KDD):
  1. Data Selection       : Seleksi 13 atribut asesmen & target dari 'Konsultasi Karir.xlsx'
  2. Preprocessing        : Pembersihan noise, duplikasi, dan penormalan format teks
  3. Transformation       : Pemisahan fitur numerik kontinu & kategorikal/multi-label
  4. Data Mining          : Optimasi Hyperparameter Tuning & Pelatihan Hybrid Naive Bayes
  5. Interpretation/Eval  : Evaluasi Confusion Matrix (4x4), Accuracy, Precision, Recall, F1-Score
Menghasilkan artefak terlatih 'naive_bayes_model.joblib' & 'evaluation_metrics.json'.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, List
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedKFold, train_test_split

from backend.ml.hybrid_naive_bayes import HybridNaiveBayesPipeline
from backend.ml.schema_mapper import (
    CATEGORICAL_FEATURES,
    CLASS_LABELS,
    METRIC_LABELS,
    NUMERIC_FEATURES,
    map_dataframe_columns,
)

ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_DATASET_PATH = ROOT_DIR / "dataset" / "Konsultasi Karir.xlsx"
ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
MODEL_PATH = ARTIFACTS_DIR / "naive_bayes_model.joblib"
METRICS_PATH = ARTIFACTS_DIR / "evaluation_metrics.json"


def train_and_export(dataset_path: Path = DEFAULT_DATASET_PATH) -> Dict[str, Any]:
    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset latih tidak ditemukan: {dataset_path}")

    # 1. KDD - DATA SELECTION
    raw_df = pd.read_excel(dataset_path)
    total_raw_rows, total_raw_cols = raw_df.shape
    mapped_df, missing_cols = map_dataframe_columns(raw_df, require_target=True)
    if missing_cols:
        raise ValueError(f"Kolom dataset latih tidak lengkap: {missing_cols}")

    # 2. KDD - PREPROCESSING (Cleaning label kosong & duplikasi identik pada fitur+target)
    feature_cols = NUMERIC_FEATURES + CATEGORICAL_FEATURES
    clean_df = mapped_df.dropna(subset=["verdict_kesiapan"]).copy()
    clean_df["verdict_kesiapan"] = clean_df["verdict_kesiapan"].astype(str).str.strip()
    clean_df = clean_df[clean_df["verdict_kesiapan"].isin(CLASS_LABELS)].copy()

    before_dedup = len(clean_df)
    clean_df = clean_df.drop_duplicates(subset=feature_cols + ["verdict_kesiapan"]).reset_index(drop=True)
    duplicates_removed = before_dedup - len(clean_df)

    X = clean_df[feature_cols].copy()
    y = clean_df["verdict_kesiapan"].copy()

    # 3 & 4. KDD - TRANSFORMATION & DATA MINING (Stratified Split 80:20 + Hyperparameter Tuning)
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y,
    )

    param_grid = [
        {"alpha": alpha, "var_smoothing": vs}
        for alpha in [0.25, 0.5, 1.0, 2.0]
        for vs in [1e-9, 1e-6, 1e-3, 1e-2, 5e-2]
    ]

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    best_params = {"alpha": 1.0, "var_smoothing": 1e-6}
    best_cv_score = -1.0
    tuning_history: List[Dict[str, Any]] = []

    for params in param_grid:
        fold_f1_weighted = []
        fold_acc = []
        for tr_idx, val_idx in skf.split(X_train, y_train):
            model_cv = HybridNaiveBayesPipeline(**params)
            model_cv.fit(X_train.iloc[tr_idx], y_train.iloc[tr_idx])
            preds_val = model_cv.predict(X_train.iloc[val_idx])
            fold_f1_weighted.append(f1_score(y_train.iloc[val_idx], preds_val, average="weighted", zero_division=0))
            fold_acc.append(accuracy_score(y_train.iloc[val_idx], preds_val))

        mean_f1 = float(np.mean(fold_f1_weighted))
        mean_acc = float(np.mean(fold_acc))
        tuning_history.append(
            {
                "alpha": params["alpha"],
                "var_smoothing": params["var_smoothing"],
                "cv_accuracy": round(mean_acc, 4),
                "cv_f1_weighted": round(mean_f1, 4),
            }
        )
        if mean_f1 > best_cv_score:
            best_cv_score = mean_f1
            best_params = params

    # Evaluasi pada Holdout Test Set (20%)
    eval_model = HybridNaiveBayesPipeline(**best_params)
    eval_model.fit(X_train, y_train)
    y_pred = eval_model.predict(X_test)

    # 5. KDD - INTERPRETATION / EVALUATION (Confusion Matrix 4x4)
    cm = confusion_matrix(y_test, y_pred, labels=CLASS_LABELS)
    acc = float(accuracy_score(y_test, y_pred))
    prec_macro = float(precision_score(y_test, y_pred, average="macro", zero_division=0))
    rec_macro = float(recall_score(y_test, y_pred, average="macro", zero_division=0))
    f1_macro = float(f1_score(y_test, y_pred, average="macro", zero_division=0))

    prec_weighted = float(precision_score(y_test, y_pred, average="weighted", zero_division=0))
    rec_weighted = float(recall_score(y_test, y_pred, average="weighted", zero_division=0))
    f1_weighted = float(f1_score(y_test, y_pred, average="weighted", zero_division=0))

    report_dict = classification_report(
        y_test,
        y_pred,
        labels=CLASS_LABELS,
        output_dict=True,
        zero_division=0,
    )

    per_class_metrics = []
    for cls in CLASS_LABELS:
        cls_rep = report_dict.get(cls, {})
        per_class_metrics.append(
            {
                "kelas": cls,
                "precision": round(float(cls_rep.get("precision", 0.0)), 4),
                "recall": round(float(cls_rep.get("recall", 0.0)), 4),
                "f1_score": round(float(cls_rep.get("f1-score", 0.0)), 4),
                "support_uji": int(cls_rep.get("support", 0)),
                "total_dataset": int((y == cls).sum()),
            }
        )

    # Latih Model Produksi Final pada 100% data bersih tervalidasi lalu ekspor artefak .joblib
    final_model = HybridNaiveBayesPipeline(**best_params)
    final_model.fit(X, y)

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(final_model, MODEL_PATH)

    # Ekstrak parameter Prior P(Ck) & rata-rata metrik per kelas untuk transparansi model di Dashboard
    priors = {
        str(cls): round(float(np.exp(log_p)), 4)
        for cls, log_p in zip(final_model.classes_, final_model.class_log_prior_)
    }

    gaussian_means_by_class: Dict[str, Dict[str, float]] = {}
    for cls_idx, cls_name in enumerate(final_model.classes_):
        means_vec = final_model.gaussian_nb_.theta_[cls_idx]
        gaussian_means_by_class[str(cls_name)] = {
            METRIC_LABELS.get(feat, feat.upper()): round(float(means_vec[f_idx]), 2)
            for f_idx, feat in enumerate(NUMERIC_FEATURES)
        }

    metadata: Dict[str, Any] = {
        "model_name": "Hybrid Naive Bayes Classifier (GaussianNB + CategoricalNB Laplace Smoothing)",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset_source": dataset_path.name,
        "kdd_summary": {
            "raw_rows": int(total_raw_rows),
            "raw_columns": int(total_raw_cols),
            "selected_features_count": len(feature_cols),
            "numeric_features": NUMERIC_FEATURES,
            "categorical_features": CATEGORICAL_FEATURES,
            "duplicates_removed": int(duplicates_removed),
            "clean_rows": int(len(clean_df)),
            "train_rows": int(len(X_train)),
            "test_rows": int(len(X_test)),
        },
        "best_hyperparameters": best_params,
        "cv_5fold_f1_weighted": round(best_cv_score, 4),
        "evaluation": {
            "accuracy": round(acc, 4),
            "precision_weighted": round(prec_weighted, 4),
            "recall_weighted": round(rec_weighted, 4),
            "f1_weighted": round(f1_weighted, 4),
            "precision_macro": round(prec_macro, 4),
            "recall_macro": round(rec_macro, 4),
            "f1_macro": round(f1_macro, 4),
            "labels": CLASS_LABELS,
            "confusion_matrix": cm.tolist(),
            "per_class": per_class_metrics,
        },
        "class_priors": priors,
        "feature_means_by_class": gaussian_means_by_class,
    }

    METRICS_PATH.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    return metadata


if __name__ == "__main__":
    result = train_and_export()
    print("=== KDD & HYBRID NAIVE BAYES TRAINING SELESAI ===")
    print(f"Data Mentah   : {result['kdd_summary']['raw_rows']} baris x {result['kdd_summary']['raw_columns']} kolom")
    print(f"Data Bersih   : {result['kdd_summary']['clean_rows']} baris (Duplikat dihapus: {result['kdd_summary']['duplicates_removed']})")
    print(f"Best Params   : {result['best_hyperparameters']} | 5-Fold CV F1={result['cv_5fold_f1_weighted']:.4f}")
    print(f"Test Accuracy : {result['evaluation']['accuracy']*100:.2f}%")
    print(f"F1 Weighted   : {result['evaluation']['f1_weighted']*100:.2f}% | F1 Macro: {result['evaluation']['f1_macro']*100:.2f}%")
    print("Confusion Matrix (4x4):", result["evaluation"]["confusion_matrix"])
