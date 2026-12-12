import React from "react";
import {
  Award,
  BookOpen,
  Brain,
  Briefcase,
  Building2,
  CheckCircle2,
  FileSpreadsheet,
  GraduationCap,
  Mail,
  Sparkles,
  X,
} from "lucide-react";
import {
  CLASS_LABELS,
  COGNITIVE_STYLE_LABELS,
  METRIC_DEFINITIONS,
  VERDICT_META,
  WORK_STYLE_LABELS,
  formatDateTimeID,
  formatPercent,
} from "../constants/verdictTheme";

export default function CandidateDetailModal({ candidate, onClose }) {
  if (!candidate) return null;

  const hasil = candidate.hasil_klasifikasi || {};
  const verdict = hasil.verdict_kesiapan || "Siap Masuk Industri";
  const vMeta = VERDICT_META[verdict] || VERDICT_META["Siap Masuk Industri"];

  const workValuesList = (candidate.work_values || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        className="relative max-h-[90vh] w-full max-w-3xl overflow-y-auto rounded-2xl border border-slate-200 bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header Modal */}
        <div className="sticky top-0 z-10 flex items-start justify-between border-b border-slate-200 bg-vinix-navy px-6 py-5 text-white">
          <div>
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-amber-400">
              <Sparkles className="h-3.5 w-3.5" />
              <span>Detail Asesmen & Probabilitas Posterior Naive Bayes</span>
            </div>
            <h3 className="mt-1 text-xl font-bold">{candidate.nama_kandidat}</h3>
            <div className="mt-1.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-300">
              <span className="inline-flex items-center gap-1">
                <Building2 className="h-3.5 w-3.5 text-amber-400" />
                {candidate.asal_instansi || "Instansi tidak dicantumkan"}
              </span>
              <span className="inline-flex items-center gap-1">
                <BookOpen className="h-3.5 w-3.5 text-amber-400" />
                {candidate.jurusan || "Jurusan tidak dicantumkan"}
              </span>
              {candidate.email_kandidat && (
                <span className="inline-flex items-center gap-1">
                  <Mail className="h-3.5 w-3.5 text-amber-400" />
                  {candidate.email_kandidat}
                </span>
              )}
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg bg-white/10 p-2 text-slate-200 transition hover:bg-white/20 hover:text-white"
            aria-label="Tutup modal"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="space-y-6 p-6">
          {/* Banner Keputusan Verdict (argmax) */}
          <div className={`rounded-xl border p-4 ${vMeta.softBg}`}>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Keputusan Klasifikasi (Argmax Posterior)
                </p>
                <div className="mt-1 flex items-center gap-2.5">
                  <span
                    className={`inline-flex items-center gap-1.5 rounded-full border px-3.5 py-1 text-sm font-bold ${vMeta.badgeClass}`}
                  >
                    <CheckCircle2 className="h-4 w-4" />
                    {verdict}
                  </span>
                  <span className="text-sm font-semibold text-slate-700">
                    Keyakinan: {formatPercent(hasil.confidence, 2)}
                  </span>
                </div>
              </div>
              <div className="text-right text-xs text-slate-600">
                <div className="inline-flex items-center gap-1 font-medium">
                  <GraduationCap className="h-4 w-4 text-slate-700" />
                  IPK: <strong className="text-slate-900">{candidate.ipk?.toFixed(2) ?? "-"}</strong> / 4.00
                </div>
                <p className="mt-0.5 text-[11px] text-slate-500">
                  ID Asesmen #{candidate.id_asesmen} • Batch #{candidate.id_batch}
                </p>
              </div>
            </div>
            <p className="mt-2.5 text-xs leading-relaxed text-slate-700">{vMeta.shortDesc}</p>
          </div>

          {/* Distribusi Probabilitas Posterior 4 Kelas P(Ck | X) */}
          <div>
            <div className="mb-3 flex items-center justify-between">
              <h4 className="flex items-center gap-2 text-sm font-bold text-slate-900">
                <Award className="h-4 w-4 text-amber-600" />
                Distribusi Probabilitas Posterior P(Ck | X)
              </h4>
              <span className="text-xs text-slate-500">Skala DECIMAL(5,4) — Total = 1.0000</span>
            </div>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              {CLASS_LABELS.map((cls) => {
                const meta = VERDICT_META[cls];
                const rawProb = Number(hasil[meta.probKey] ?? 0);
                const isWinner = cls === verdict;
                return (
                  <div
                    key={cls}
                    className={`rounded-xl border p-3.5 transition ${
                      isWinner
                        ? "border-slate-900 bg-slate-900/5 ring-1 ring-slate-900/10"
                        : "border-slate-200 bg-slate-50/60"
                    }`}
                  >
                    <div className="flex items-center justify-between text-xs">
                      <span className="flex items-center gap-1.5 font-semibold text-slate-800">
                        <span className={`h-2.5 w-2.5 rounded-full ${meta.dotClass}`} />
                        {cls}
                        {isWinner && (
                          <span className="rounded bg-slate-900 px-1.5 py-0.5 text-[10px] font-bold text-amber-300">
                            MAX
                          </span>
                        )}
                      </span>
                      <span className="font-mono font-bold text-slate-900">
                        {rawProb.toFixed(4)} ({formatPercent(rawProb, 2)})
                      </span>
                    </div>
                    <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-200">
                      <div
                        className={`h-full rounded-full transition-all duration-500 ${meta.barClass}`}
                        style={{ width: `${Math.min(rawProb * 100, 100)}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Profil Skor Metrik Asesmen M1 - M9 */}
          <div>
            <h4 className="mb-3 text-sm font-bold text-slate-900">
              Profil 9 Dimensi Metrik Asesmen Karir (M1 – M9)
            </h4>
            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-3">
              {METRIC_DEFINITIONS.map((m) => {
                const val = Number(candidate[m.key] ?? 0);
                const pct = Math.min((val / m.max) * 100, 100);
                return (
                  <div
                    key={m.key}
                    className="rounded-xl border border-slate-200 bg-white p-3 shadow-sm"
                  >
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-semibold text-slate-700">
                        <span className="mr-1 rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] font-bold text-slate-800">
                          {m.code}
                        </span>
                        {m.name}
                      </span>
                      <span className="font-mono font-bold text-slate-900">
                        {val.toFixed(1)}
                        <span className="text-slate-400">/{m.max}</span>
                      </span>
                    </div>
                    <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-vinix-navy to-amber-500"
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Atribut Psikometrik & Preferensi Kerja */}
          <div className="grid grid-cols-1 gap-4 rounded-xl border border-slate-200 bg-slate-50 p-4 sm:grid-cols-3">
            <div>
              <p className="flex items-center gap-1.5 text-xs font-semibold text-slate-500">
                <Briefcase className="h-3.5 w-3.5 text-slate-700" />
                Work Style (Gaya Kerja)
              </p>
              <p className="mt-1 text-sm font-bold capitalize text-slate-900">
                {WORK_STYLE_LABELS[candidate.work_style] || candidate.work_style || "-"}
              </p>
            </div>
            <div>
              <p className="flex items-center gap-1.5 text-xs font-semibold text-slate-500">
                <Brain className="h-3.5 w-3.5 text-slate-700" />
                Cognitive Style (Kognitif)
              </p>
              <p className="mt-1 text-sm font-bold capitalize text-slate-900">
                {COGNITIVE_STYLE_LABELS[candidate.cognitive_style] ||
                  candidate.cognitive_style ||
                  "-"}
              </p>
            </div>
            <div>
              <p className="text-xs font-semibold text-slate-500">Work Values (Nilai Kerja)</p>
              <div className="mt-1.5 flex flex-wrap gap-1.5">
                {workValuesList.length > 0 ? (
                  workValuesList.map((tok) => (
                    <span
                      key={tok}
                      className="rounded-md border border-amber-200 bg-amber-50 px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-amber-900"
                    >
                      {tok}
                    </span>
                  ))
                ) : (
                  <span className="text-xs text-slate-400">-</span>
                )}
              </div>
            </div>
          </div>

          {/* Footer Info Batch */}
          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 pt-4 text-xs text-slate-500">
            <span className="inline-flex items-center gap-1.5">
              <FileSpreadsheet className="h-4 w-4 text-emerald-600" />
              Sumber Berkas: <strong className="text-slate-700">{candidate.nama_file_batch || "-"}</strong>
            </span>
            <span>Diklasifikasikan: {formatDateTimeID(hasil.classified_at)}</span>
          </div>
        </div>
      </div>
    </div>
  );
}
