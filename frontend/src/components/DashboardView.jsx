import React, { useCallback, useEffect, useState } from "react";
import {
  Activity,
  ArrowUpRight,
  Award,
  BarChart3,
  Building2,
  CheckCircle2,
  FileSpreadsheet,
  FolderKanban,
  GraduationCap,
  Layers,
  RefreshCw,
  Sparkles,
  UploadCloud,
  Users,
} from "lucide-react";
import {
  CLASS_LABELS,
  COGNITIVE_STYLE_LABELS,
  VERDICT_META,
  WORK_STYLE_LABELS,
  formatDateTimeID,
} from "../constants/verdictTheme";
import { apiClient } from "../services/api";

function VerdictDonutChart({ distribution, totalKandidat }) {
  const radius = 62;
  const circumference = 2 * Math.PI * radius;
  let cumulativeFraction = 0;

  return (
    <div className="flex flex-col items-center gap-5">
      <div className="relative flex h-44 w-44 shrink-0 items-center justify-center">
        <svg className="h-full w-full -rotate-90 transform" viewBox="0 0 160 160">
          <circle
            cx="80"
            cy="80"
            r={radius}
            fill="transparent"
            stroke="#E2E8F0"
            strokeWidth="20"
          />
          {totalKandidat > 0 &&
            distribution.map((item) => {
              const fraction = item.jumlah / totalKandidat;
              if (fraction <= 0) return null;
              const dashLength = fraction * circumference;
              const dashOffset = -cumulativeFraction * circumference;
              cumulativeFraction += fraction;
              const color = VERDICT_META[item.verdict]?.hex || "#2563EB";
              return (
                <circle
                  key={item.verdict}
                  cx="80"
                  cy="80"
                  r={radius}
                  fill="transparent"
                  stroke={color}
                  strokeWidth="20"
                  strokeDasharray={`${dashLength} ${circumference}`}
                  strokeDashoffset={dashOffset}
                />
              );
            })}
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
          <span className="text-2xl font-extrabold text-slate-900">{totalKandidat}</span>
          <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            Kandidat
          </span>
        </div>
      </div>

      <div className="w-full space-y-2.5">
        {CLASS_LABELS.map((lbl) => {
          const entry = distribution.find((d) => d.verdict === lbl) || {
            verdict: lbl,
            jumlah: 0,
            persentase: 0,
          };
          const meta = VERDICT_META[lbl];
          return (
            <div
              key={lbl}
              className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50/80 px-3.5 py-2"
            >
              <div className="flex items-center gap-2.5">
                <span className={`h-3 w-3 rounded-full ${meta.dotClass}`} />
                <span className="text-xs font-semibold text-slate-800">{lbl}</span>
              </div>
              <div className="text-right text-xs">
                <span className="font-bold text-slate-900">{entry.jumlah}</span>
                <span className="ml-1.5 text-slate-500">({entry.persentase.toFixed(1)}%)</span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default function DashboardView({ onNavigate, onSelectBatchFilter }) {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [sampleLoading, setSampleLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  const fetchStats = useCallback(async () => {
    setLoading(true);
    setErrorMsg("");
    try {
      const res = await apiClient.getDashboardStats();
      setStats(res);
    } catch (err) {
      setErrorMsg(err.message || "Gagal memuat statistik dashboard.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchStats();
  }, [fetchStats]);

  const handleLoadDemoSample = async () => {
    setSampleLoading(true);
    try {
      await apiClient.loadDemoSampleBatch();
      await fetchStats();
    } catch (err) {
      setErrorMsg(err.message || "Gagal memuat sampel kandidat.");
    } finally {
      setSampleLoading(false);
    }
  };

  if (loading && !stats) {
    return (
      <div className="flex min-h-[55vh] items-center justify-center">
        <div className="flex items-center gap-3 rounded-xl border border-slate-200 bg-white px-5 py-3.5 text-sm font-semibold text-slate-700 shadow-sm">
          <RefreshCw className="h-4 w-4 animate-spin text-amber-600" />
          Memuat Dashboard Analitik Kesiapan Karir...
        </div>
      </div>
    );
  }

  const summary = stats?.summary || {
    total_batches: 0,
    total_kandidat: 0,
    sangat_siap: 0,
    siap_industri: 0,
    hampir_siap: 0,
    perlu_persiapan: 0,
    avg_ipk: 0,
    readiness_rate_pct: 0,
  };
  const evalAcc = (stats?.model_evaluation?.evaluation?.accuracy || 0) * 100;

  return (
    <div className="space-y-6">
      {/* Header Bagian */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-slate-900">
            Dashboard Statistik Kesiapan Karir
          </h1>
          <p className="mt-0.5 text-sm text-slate-500">
            Ringkasan eksekutif hasil klasifikasi kandidat berbasis metrik asesmen M1–M9 PT Vinix
            Seven Aurum.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={fetchStats}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-bold text-slate-700 shadow-sm transition hover:bg-slate-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Segarkan
          </button>
          <button
            type="button"
            onClick={() => onNavigate("upload")}
            className="inline-flex items-center gap-2 rounded-xl bg-vinix-navy px-4 py-2 text-xs font-bold text-white shadow-md shadow-slate-900/10 transition hover:bg-vinix-slate"
          >
            <UploadCloud className="h-4 w-4 text-amber-400" />
            Unggah Berkas Excel Baru
          </button>
        </div>
      </div>

      {errorMsg && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-xs font-medium text-rose-800">
          {errorMsg}
        </div>
      )}

      {/* Banner Kosong Awal (Jika Belum Ada Batch Diunggah) */}
      {summary.total_kandidat === 0 && (
        <div className="rounded-2xl border border-amber-200 bg-gradient-to-r from-amber-50 via-white to-slate-50 p-6 shadow-sm">
          <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-100 px-3 py-1 text-xs font-bold text-amber-900">
                <Sparkles className="h-3.5 w-3.5 text-amber-600" />
                Siap Menerima Data Asesmen Baru
              </span>
              <h2 className="mt-2 text-lg font-extrabold text-slate-900">
                Belum ada batch kandidat yang diunggah ke basis data
              </h2>
              <p className="mt-1 max-w-2xl text-xs leading-relaxed text-slate-600">
                Model Hybrid Naive Bayes telah dilatih pada 2.975 data historis{" "}
                <strong>Konsultasi Karir.xlsx</strong> dengan akurasi uji{" "}
                <strong>{evalAcc.toFixed(2)}%</strong>. Unggah berkas Excel peserta atau muat sampel
                batch untuk melihat visualisasi penuh.
              </p>
            </div>
            <div className="flex shrink-0 flex-wrap gap-2.5">
              <button
                type="button"
                disabled={sampleLoading}
                onClick={handleLoadDemoSample}
                className="inline-flex items-center gap-2 rounded-xl border border-amber-400 bg-amber-400/20 px-4 py-2.5 text-xs font-bold text-amber-950 transition hover:bg-amber-400/30 disabled:opacity-60"
              >
                <FileSpreadsheet className="h-4 w-4 text-amber-700" />
                {sampleLoading ? "Memproses Sampel..." : "Muat Sampel 35 Kandidat VINIX7"}
              </button>
              <button
                type="button"
                onClick={() => onNavigate("upload")}
                className="inline-flex items-center gap-2 rounded-xl bg-vinix-navy px-4 py-2.5 text-xs font-bold text-white transition hover:bg-vinix-slate"
              >
                <UploadCloud className="h-4 w-4 text-amber-400" />
                Unggah Excel Mandiri
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Kartu KPI Utama */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
              Total Kandidat
            </span>
            <span className="rounded-xl bg-slate-900/5 p-2.5 text-vinix-navy">
              <Users className="h-5 w-5" />
            </span>
          </div>
          <p className="mt-3 text-3xl font-extrabold text-slate-900">{summary.total_kandidat}</p>
          <p className="mt-1 text-xs text-slate-500">
            Dari <strong className="text-slate-700">{summary.total_batches}</strong> batch berkas
            Excel terproses
          </p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
              Rasio Kesiapan Industri
            </span>
            <span className="rounded-xl bg-emerald-50 p-2.5 text-emerald-600">
              <CheckCircle2 className="h-5 w-5" />
            </span>
          </div>
          <p className="mt-3 text-3xl font-extrabold text-emerald-700">
            {summary.readiness_rate_pct.toFixed(1)}%
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Gabungan <strong>{summary.sangat_siap}</strong> Sangat Siap &{" "}
            <strong>{summary.siap_industri}</strong> Siap Industri
          </p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
              Rata-Rata IPK Peserta
            </span>
            <span className="rounded-xl bg-blue-50 p-2.5 text-blue-600">
              <GraduationCap className="h-5 w-5" />
            </span>
          </div>
          <p className="mt-3 text-3xl font-extrabold text-slate-900">
            {summary.avg_ipk > 0 ? summary.avg_ipk.toFixed(2) : "-"}
          </p>
          <p className="mt-1 text-xs text-slate-500">Skala Indeks Prestasi Kumulatif (0.00–4.00)</p>
        </div>

        <div
          onClick={() => onNavigate("evaluation")}
          className="cursor-pointer rounded-2xl border border-slate-200 bg-gradient-to-br from-vinix-navy to-vinix-slate p-5 text-white shadow-sm transition hover:shadow-md"
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-amber-400">
              Akurasi Model KDD
            </span>
            <span className="rounded-xl bg-white/10 p-2.5 text-amber-300">
              <Award className="h-5 w-5" />
            </span>
          </div>
          <p className="mt-3 text-3xl font-extrabold text-white">{evalAcc.toFixed(2)}%</p>
          <p className="mt-1 flex items-center gap-1 text-xs text-slate-300">
            <span>Lihat Confusion Matrix 4×4</span>
            <ArrowUpRight className="h-3.5 w-3.5 text-amber-400" />
          </p>
        </div>
      </div>

      {/* Grafik Proporsi Verdict & Rata-rata Skor M1-M9 */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-5">
          <div className="mb-5 flex items-center justify-between">
            <div>
              <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
                <Layers className="h-4 w-4 text-amber-600" />
                Distribusi 4 Kelas Kesiapan
              </h3>
              <p className="text-xs text-slate-500">Proporsi hasil prediksi Hybrid Naive Bayes</p>
            </div>
          </div>
          <VerdictDonutChart
            distribution={stats?.verdict_distribution || []}
            totalKandidat={summary.total_kandidat}
          />
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-7">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
                <BarChart3 className="h-4 w-4 text-amber-600" />
                Profil Rata-Rata Skor Asesmen (M1 – M9)
              </h3>
              <p className="text-xs text-slate-500">
                Perbandingan rata-rata skor kandidat terhadap skala maksimum tiap dimensi
              </p>
            </div>
          </div>

          <div className="space-y-3">
            {(stats?.metric_averages || []).map((m) => (
              <div key={m.key}>
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-slate-700">{m.label}</span>
                  <span className="font-mono font-bold text-slate-900">
                    {m.average.toFixed(2)}{" "}
                    <span className="font-normal text-slate-400">/ {m.max_scale}</span>{" "}
                    <span className="ml-1 text-[11px] text-amber-700">({m.percentage}%)</span>
                  </span>
                </div>
                <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-slate-100">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-vinix-navy via-blue-700 to-amber-500 transition-all duration-500"
                    style={{ width: `${m.percentage}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Baris Bawah: Instansi Teratas, Gaya Psikometrik, dan Riwayat Batch Terbaru */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-5">
          <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Building2 className="h-4 w-4 text-amber-600" />
            Asal Instansi & Profil Psikometrik
          </h3>
          <p className="mb-4 text-xs text-slate-500">
            Sebaran perguruan tinggi teratas dan kecenderungan kognitif peserta
          </p>

          {(stats?.top_instansi || []).length > 0 ? (
            <div className="space-y-2">
              {stats.top_instansi.map((inst) => (
                <div
                  key={inst.instansi}
                  className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50 px-3.5 py-2 text-xs"
                >
                  <span className="truncate pr-3 font-semibold text-slate-800">
                    {inst.instansi}
                  </span>
                  <span className="shrink-0 rounded-md bg-slate-900 px-2 py-0.5 font-mono font-bold text-amber-300">
                    {inst.jumlah} peserta
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <p className="rounded-xl border border-dashed border-slate-200 p-4 text-center text-xs text-slate-400">
              Data instansi akan tampil setelah berkas Excel diunggah.
            </p>
          )}

          {(stats?.cognitive_style_distribution || []).length > 0 && (
            <div className="mt-4 border-t border-slate-100 pt-4">
              <p className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
                Gaya Kognitif & Gaya Kerja Dominan
              </p>
              <div className="flex flex-wrap gap-1.5">
                {stats.cognitive_style_distribution.map((c) => (
                  <span
                    key={`cog-${c.style}`}
                    className="rounded-lg border border-blue-200 bg-blue-50 px-2.5 py-1 text-[11px] font-semibold text-blue-900"
                  >
                    {COGNITIVE_STYLE_LABELS[c.style] || c.style}: <strong>{c.jumlah}</strong>
                  </span>
                ))}
                {(stats.work_style_distribution || []).map((w) => (
                  <span
                    key={`ws-${w.style}`}
                    className="rounded-lg border border-amber-200 bg-amber-50 px-2.5 py-1 text-[11px] font-semibold text-amber-900"
                  >
                    {WORK_STYLE_LABELS[w.style] || w.style}: <strong>{w.jumlah}</strong>
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-7">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
                <FolderKanban className="h-4 w-4 text-amber-600" />
                Riwayat Batch Unggahan Terbaru
              </h3>
              <p className="text-xs text-slate-500">
                Klik pada salah satu batch untuk menelusuri atau mengekspor hasil kandidatnya
              </p>
            </div>
            <button
              type="button"
              onClick={() => onNavigate("results")}
              className="text-xs font-bold text-vinix-navy hover:underline"
            >
              Kelola Semua →
            </button>
          </div>

          {(stats?.recent_batches || []).length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                    <th className="pb-2.5 pr-3">Batch & Berkas</th>
                    <th className="pb-2.5 px-3">Baris</th>
                    <th className="pb-2.5 px-3">Sebaran Verdict</th>
                    <th className="pb-2.5 pl-3 text-right">Waktu Unggah</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {stats.recent_batches.map((b) => {
                    const vc = b.verdict_counts || {};
                    return (
                      <tr
                        key={b.id_batch}
                        onClick={() => onSelectBatchFilter(b.id_batch)}
                        className="cursor-pointer transition hover:bg-slate-50"
                      >
                        <td className="py-3 pr-3">
                          <p className="font-bold text-slate-900">
                            #{b.id_batch} — {b.nama_file}
                          </p>
                          <p className="text-[11px] text-slate-500">Oleh: {b.nama_admin || "Admin"}</p>
                        </td>
                        <td className="px-3 py-3 font-mono font-bold text-slate-800">
                          {b.total_baris}
                        </td>
                        <td className="px-3 py-3">
                          <div className="flex flex-wrap gap-1">
                            {CLASS_LABELS.map((lbl) => {
                              const count = vc[lbl] || 0;
                              if (count === 0) return null;
                              return (
                                <span
                                  key={lbl}
                                  className={`rounded-full border px-2 py-0.5 text-[10px] font-bold ${VERDICT_META[lbl].badgeClass}`}
                                >
                                  {lbl}: {count}
                                </span>
                              );
                            })}
                          </div>
                        </td>
                        <td className="py-3 pl-3 text-right text-slate-500">
                          {formatDateTimeID(b.uploaded_at)}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 py-10 text-center">
              <Activity className="h-8 w-8 text-slate-300" />
              <p className="mt-2 text-xs font-semibold text-slate-500">
                Belum ada riwayat batch klasifikasi.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
