import React, { useEffect, useState } from "react";
import {
  Award,
  CheckCircle2,
  Cpu,
  Database,
  Grid,
  Layers,
  RefreshCw,
  Sliders,
} from "lucide-react";
import { CLASS_LABELS, VERDICT_META, formatDateTimeID } from "../constants/verdictTheme";
import { apiClient } from "../services/api";

export default function ModelEvaluationView() {
  const [modelMeta, setModelMeta] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    apiClient
      .getModelEvaluation()
      .then((res) => {
        if (active) setModelMeta(res.model_evaluation);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return (
      <div className="flex min-h-[50vh] items-center justify-center">
        <div className="flex items-center gap-2.5 rounded-xl border border-slate-200 bg-white px-5 py-3 text-xs font-bold text-slate-700 shadow-sm">
          <RefreshCw className="h-4 w-4 animate-spin text-amber-600" />
          Memuat Metrik Evaluasi KDD & Confusion Matrix...
        </div>
      </div>
    );
  }

  if (!modelMeta) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
        Metadata evaluasi model belum tersedia.
      </div>
    );
  }

  const kdd = modelMeta.kdd_summary || {};
  const ev = modelMeta.evaluation || {};
  const cm = ev.confusion_matrix || [];
  const labels = ev.labels || CLASS_LABELS;
  const maxCellVal = Math.max(1, ...cm.flat());

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-extrabold tracking-tight text-slate-900">
          Evaluasi KDD & Confusion Matrix Model Naive Bayes
        </h1>
        <p className="mt-0.5 text-sm text-slate-500">
          Transparansi parameter probabilistik, tahapan Knowledge Discovery in Databases (KDD), dan
          pengujian performa model pada dataset <strong>{modelMeta.dataset_source}</strong>.
        </p>
      </div>

      {/* Ringkasan 5 Tahap KDD */}
      <div className="rounded-2xl border border-slate-200 bg-gradient-to-r from-vinix-navy via-vinix-slate to-slate-900 p-6 text-white shadow-md">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-white/10 pb-4">
          <div>
            <p className="text-xs font-bold uppercase tracking-widest text-amber-400">
              Arsitektur Algoritma Terlatih (.joblib)
            </p>
            <h2 className="mt-1 text-lg font-extrabold">{modelMeta.model_name}</h2>
          </div>
          <span className="rounded-lg border border-white/15 bg-white/10 px-3 py-1 text-xs text-slate-200">
            Dilatih: {formatDateTimeID(modelMeta.trained_at)}
          </span>
        </div>

        <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-5">
          <div>
            <p className="text-[11px] uppercase tracking-wider text-slate-400">1. Data Mentah</p>
            <p className="mt-1 text-lg font-extrabold text-white">
              {kdd.raw_rows} × {kdd.raw_columns}
            </p>
            <p className="text-[11px] text-slate-300">Baris × Kolom Excel</p>
          </div>
          <div>
            <p className="text-[11px] uppercase tracking-wider text-slate-400">2. Seleksi Fitur</p>
            <p className="mt-1 text-lg font-extrabold text-amber-300">
              {kdd.selected_features_count} Atribut
            </p>
            <p className="text-[11px] text-slate-300">10 Numerik + 3 Kategorikal</p>
          </div>
          <div>
            <p className="text-[11px] uppercase tracking-wider text-slate-400">3. Data Bersih</p>
            <p className="mt-1 text-lg font-extrabold text-white">{kdd.clean_rows} Baris</p>
            <p className="text-[11px] text-slate-300">{kdd.duplicates_removed} duplikat dihapus</p>
          </div>
          <div>
            <p className="text-[11px] uppercase tracking-wider text-slate-400">4. Pembagian Uji</p>
            <p className="mt-1 text-lg font-extrabold text-white">
              {kdd.train_rows} : {kdd.test_rows}
            </p>
            <p className="text-[11px] text-slate-300">Stratified Split 80:20</p>
          </div>
          <div>
            <p className="text-[11px] uppercase tracking-wider text-slate-400">
              5. Hyperparameter
            </p>
            <p className="mt-1 font-mono text-sm font-extrabold text-emerald-300">
              α={modelMeta.best_hyperparameters?.alpha}, vs=
              {modelMeta.best_hyperparameters?.var_smoothing}
            </p>
            <p className="text-[11px] text-slate-300">
              5-Fold CV F1: {(modelMeta.cv_5fold_f1_weighted * 100).toFixed(2)}%
            </p>
          </div>
        </div>
      </div>

      {/* Kartu Metrik Evaluasi Utama */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {[
          {
            label: "Accuracy (Akurasi Uji)",
            val: `${(ev.accuracy * 100).toFixed(2)}%`,
            sub: `Prediksi benar pada ${kdd.test_rows} sampel uji`,
            accent: "text-emerald-700",
          },
          {
            label: "Precision (Weighted)",
            val: `${(ev.precision_weighted * 100).toFixed(2)}%`,
            sub: `Macro Precision: ${(ev.precision_macro * 100).toFixed(2)}%`,
            accent: "text-blue-700",
          },
          {
            label: "Recall (Weighted)",
            val: `${(ev.recall_weighted * 100).toFixed(2)}%`,
            sub: `Macro Recall: ${(ev.recall_macro * 100).toFixed(2)}%`,
            accent: "text-indigo-700",
          },
          {
            label: "F1-Score (Weighted)",
            val: `${(ev.f1_weighted * 100).toFixed(2)}%`,
            sub: `Macro F1-Score: ${(ev.f1_macro * 100).toFixed(2)}%`,
            accent: "text-amber-700",
          },
        ].map((card) => (
          <div
            key={card.label}
            className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
          >
            <p className="text-xs font-bold uppercase tracking-wider text-slate-500">
              {card.label}
            </p>
            <p className={`mt-2 text-3xl font-extrabold ${card.accent}`}>{card.val}</p>
            <p className="mt-1 text-xs text-slate-500">{card.sub}</p>
          </div>
        ))}
      </div>

      {/* Confusion Matrix 4x4 & Tabel Per-Kelas */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-7">
          <div className="mb-4">
            <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <Grid className="h-4 w-4 text-amber-600" />
              Matriks Konfusi (4×4 Multi-Class Confusion Matrix)
            </h3>
            <p className="text-xs text-slate-500">
              Baris menunjukkan <strong>Kelas Aktual</strong> pada dataset uji (20%), sedangkan kolom
              menunjukkan <strong>Kelas Prediksi</strong> algoritma Naive Bayes.
            </p>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-xs">
              <thead>
                <tr>
                  <th className="p-2 text-left text-[11px] font-bold uppercase text-slate-400">
                    Aktual \ Prediksi
                  </th>
                  {labels.map((lbl) => (
                    <th
                      key={lbl}
                      className="p-2 text-center text-[11px] font-bold text-slate-700"
                    >
                      {lbl}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {cm.map((rowVals, rIdx) => (
                  <tr key={labels[rIdx]}>
                    <td className="whitespace-nowrap pr-3 py-2 font-bold text-slate-800">
                      {labels[rIdx]}
                    </td>
                    {rowVals.map((val, cIdx) => {
                      const isDiag = rIdx === cIdx;
                      const intensity = Math.max(0.08, val / maxCellVal);
                      const bgStyle = isDiag
                        ? {
                            backgroundColor: `rgba(15, 23, 42, ${Math.min(0.15 + intensity * 0.85, 0.95)})`,
                          }
                        : val > 0
                        ? { backgroundColor: "rgba(244, 63, 94, 0.12)" }
                        : { backgroundColor: "#F8FAFC" };

                      return (
                        <td key={`${rIdx}-${cIdx}`} className="p-1.5 text-center">
                          <div
                            style={bgStyle}
                            className={`flex h-14 flex-col items-center justify-center rounded-xl border font-mono text-sm font-extrabold ${
                              isDiag && val > 20
                                ? "border-slate-900 text-amber-300"
                                : isDiag
                                ? "border-emerald-400 text-slate-900"
                                : val > 0
                                ? "border-rose-200 text-rose-800"
                                : "border-slate-100 text-slate-400"
                            }`}
                          >
                            <span>{val}</span>
                            {isDiag && (
                              <span className="text-[9px] font-semibold uppercase opacity-80">
                                Benar
                              </span>
                            )}
                          </div>
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Metrik Per Kelas & Probabilitas Prior */}
        <div className="space-y-6 lg:col-span-5">
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <Award className="h-4 w-4 text-amber-600" />
              Performa Klasifikasi Per Kelas
            </h3>
            <p className="mb-3 text-xs text-slate-500">
              Rincian Precision, Recall, F1-Score, serta Probabilitas Prior P(Ck)
            </p>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-[11px] font-bold uppercase text-slate-500">
                    <th className="pb-2 pr-2">Kelas Verdict</th>
                    <th className="pb-2 pl-3 text-right">Prior</th>
                    <th className="pb-2 pl-3 text-right">Prec</th>
                    <th className="pb-2 pl-3 text-right">Rec</th>
                    <th className="pb-2 pl-3 text-right">F1</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(ev.per_class || []).map((row) => {
                    const prior = modelMeta.class_priors?.[row.kelas] ?? 0;
                    return (
                      <tr key={row.kelas}>
                        <td className="py-2.5 pr-2 font-bold text-slate-900">
                          <span className="inline-flex items-center gap-1.5">
                            <span
                              className={`h-2.5 w-2.5 shrink-0 rounded-full ${
                                VERDICT_META[row.kelas]?.dotClass || "bg-slate-500"
                              }`}
                            />
                            {row.kelas}
                          </span>
                        </td>
                        <td className="py-2.5 pl-3 text-right font-mono text-slate-600">
                          {prior.toFixed(4)}
                        </td>
                        <td className="py-2.5 pl-3 text-right font-mono font-semibold text-slate-800">
                          {(row.precision * 100).toFixed(1)}%
                        </td>
                        <td className="py-2.5 pl-3 text-right font-mono font-semibold text-slate-800">
                          {(row.recall * 100).toFixed(1)}%
                        </td>
                        <td className="py-2.5 pl-3 text-right font-mono font-bold text-emerald-700">
                          {(row.f1_score * 100).toFixed(1)}%
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-slate-50 p-5 text-xs text-slate-700">
            <p className="flex items-center gap-1.5 font-bold text-slate-900">
              <Sliders className="h-4 w-4 text-amber-600" />
              Catatan Metodologi Pencegahan Data Leakage
            </p>
            <p className="mt-1.5 leading-relaxed text-slate-600">
              Sesuai prinsip KDD & skema ERD, kolom agregat turunan (<code>Total Score</code> dan{" "}
              <code>Archetype</code>) dieksklusi pada tahap <em>Data Selection</em> agar model
              mempelajari pola murni dari ke-13 fitur asesmen individual serta menerapkan{" "}
              <strong>Laplace Smoothing (α = {modelMeta.best_hyperparameters?.alpha})</strong> untuk
              menangani ketidakseimbangan kelas.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
