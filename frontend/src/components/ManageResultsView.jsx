import React, { useCallback, useEffect, useState } from "react";
import {
  ChevronLeft,
  ChevronRight,
  Download,
  Eye,
  FileSpreadsheet,
  Filter,
  FolderKanban,
  RefreshCw,
  Search,
  Trash2,
  Users,
  X,
} from "lucide-react";
import {
  CLASS_LABELS,
  VERDICT_META,
  formatDateTimeID,
  formatPercent,
} from "../constants/verdictTheme";
import { apiClient } from "../services/api";
import CandidateDetailModal from "./CandidateDetailModal";

export default function ManageResultsView({
  initialBatchId = null,
  onClearInitialBatch,
  onDataMutated,
}) {
  const [subTab, setSubTab] = useState("candidates"); // "candidates" | "batches"
  const [batches, setBatches] = useState([]);
  const [selectedBatchId, setSelectedBatchId] = useState(
    initialBatchId ? String(initialBatchId) : ""
  );
  const [selectedVerdict, setSelectedVerdict] = useState("");
  const [searchInput, setSearchInput] = useState("");
  const [appliedSearch, setAppliedSearch] = useState("");
  const [page, setPage] = useState(1);

  const [resultsData, setResultsData] = useState({
    items: [],
    context_verdict_counts: {},
    pagination: { page: 1, per_page: 15, total_items: 0, total_pages: 1 },
  });
  const [loading, setLoading] = useState(true);
  const [exportingFmt, setExportingFmt] = useState("");
  const [detailCandidate, setDetailCandidate] = useState(null);
  const [feedbackBanner, setFeedbackBanner] = useState("");

  useEffect(() => {
    if (initialBatchId) {
      setSelectedBatchId(String(initialBatchId));
      setSubTab("candidates");
      setPage(1);
      if (onClearInitialBatch) onClearInitialBatch();
    }
  }, [initialBatchId, onClearInitialBatch]);

  const fetchBatches = useCallback(async () => {
    try {
      const res = await apiClient.getBatches();
      setBatches(res.batches || []);
    } catch {
      // Abaikan jika gagal sementara
    }
  }, []);

  const fetchResults = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiClient.getResults({
        batchId: selectedBatchId || undefined,
        verdict: selectedVerdict || undefined,
        search: appliedSearch || undefined,
        page,
        perPage: 15,
      });
      setResultsData(res);
    } catch (err) {
      setFeedbackBanner(err.message || "Gagal memuat data hasil klasifikasi.");
    } finally {
      setLoading(false);
    }
  }, [selectedBatchId, selectedVerdict, appliedSearch, page]);

  useEffect(() => {
    fetchBatches();
  }, [fetchBatches]);

  useEffect(() => {
    fetchResults();
  }, [fetchResults]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    setPage(1);
    setAppliedSearch(searchInput.trim());
  };

  const handleResetFilters = () => {
    setSelectedBatchId("");
    setSelectedVerdict("");
    setSearchInput("");
    setAppliedSearch("");
    setPage(1);
  };

  const handleExport = async (format, overrideBatchId = null) => {
    setExportingFmt(`${format}-${overrideBatchId || "filtered"}`);
    try {
      await apiClient.downloadExportFile({
        format,
        batchId: overrideBatchId || selectedBatchId || undefined,
        verdict: overrideBatchId ? undefined : selectedVerdict || undefined,
        search: overrideBatchId ? undefined : appliedSearch || undefined,
      });
    } catch (err) {
      alert(err.message);
    } finally {
      setExportingFmt("");
    }
  };

  const handleDeleteCandidate = async (cand) => {
    const confirmed = window.confirm(
      `Hapus hasil klasifikasi untuk kandidat "${cand.nama_kandidat}"?`
    );
    if (!confirmed) return;
    try {
      const res = await apiClient.deleteCandidate(cand.id_asesmen);
      setFeedbackBanner(res.message);
      await Promise.all([fetchResults(), fetchBatches()]);
      if (onDataMutated) onDataMutated();
    } catch (err) {
      alert(err.message);
    }
  };

  const handleDeleteBatch = async (batch) => {
    const confirmed = window.confirm(
      `Hapus Batch #${batch.id_batch} ("${batch.nama_file}") beserta seluruh ${batch.total_baris} data kandidat di dalamnya?`
    );
    if (!confirmed) return;
    try {
      const res = await apiClient.deleteBatch(batch.id_batch);
      setFeedbackBanner(res.message);
      if (String(batch.id_batch) === selectedBatchId) {
        setSelectedBatchId("");
      }
      await Promise.all([fetchBatches(), fetchResults()]);
      if (onDataMutated) onDataMutated();
    } catch (err) {
      alert(err.message);
    }
  };

  const totalContextCount = Object.values(resultsData.context_verdict_counts || {}).reduce(
    (acc, n) => acc + Number(n || 0),
    0
  );

  return (
    <div className="space-y-6">
      {/* Header & Tombol Ekspor Laporan */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-slate-900">
            Kelola Data & Ekspor Hasil Klasifikasi
          </h1>
          <p className="mt-0.5 text-sm text-slate-500">
            Telusuri hasil prediksi per kandidat, kelola riwayat batch unggahan, dan ekspor laporan
            resmi berformat Excel (.xlsx) maupun CSV (.csv).
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            disabled={Boolean(exportingFmt) || resultsData.pagination.total_items === 0}
            onClick={() => handleExport("xlsx")}
            className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-bold text-white shadow-sm transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Download className="h-4 w-4" />
            {exportingFmt === "xlsx-filtered" ? "Mengekspor..." : "Ekspor Excel (.xlsx)"}
          </button>
          <button
            type="button"
            disabled={Boolean(exportingFmt) || resultsData.pagination.total_items === 0}
            onClick={() => handleExport("csv")}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2 text-xs font-bold text-slate-800 shadow-sm transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Download className="h-4 w-4 text-slate-600" />
            {exportingFmt === "csv-filtered" ? "Mengekspor..." : "Ekspor CSV (.csv)"}
          </button>
        </div>
      </div>

      {feedbackBanner && (
        <div className="flex items-center justify-between rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-semibold text-emerald-900">
          <span>{feedbackBanner}</span>
          <button
            type="button"
            onClick={() => setFeedbackBanner("")}
            className="rounded p-1 text-emerald-700 hover:bg-emerald-100"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

      {/* Tab Navigasi Sub-Fitur */}
      <div className="flex flex-wrap items-center gap-2 border-b border-slate-200 pb-3">
        <button
          type="button"
          onClick={() => setSubTab("candidates")}
          className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold transition ${
            subTab === "candidates"
              ? "bg-vinix-navy text-white shadow-sm"
              : "bg-white text-slate-600 hover:bg-slate-100"
          }`}
        >
          <Users className="h-4 w-4 text-amber-400" />
          Daftar Kandidat Terklasifikasi ({resultsData.pagination.total_items})
        </button>

        <button
          type="button"
          onClick={() => setSubTab("batches")}
          className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold transition ${
            subTab === "batches"
              ? "bg-vinix-navy text-white shadow-sm"
              : "bg-white text-slate-600 hover:bg-slate-100"
          }`}
        >
          <FolderKanban className="h-4 w-4 text-amber-400" />
          Riwayat Batch Unggahan ({batches.length})
        </button>
      </div>

      {subTab === "candidates" ? (
        <div className="space-y-4">
          {/* Bar Pencarian & Filter */}
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
              <form onSubmit={handleSearchSubmit} className="relative md:col-span-6">
                <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <input
                  type="text"
                  value={searchInput}
                  onChange={(e) => setSearchInput(e.target.value)}
                  placeholder="Cari nama kandidat, instansi/kampus, atau jurusan..."
                  className="w-full rounded-xl border border-slate-300 py-2 pl-10 pr-20 text-xs text-slate-900 outline-none focus:border-vinix-navy"
                />
                <button
                  type="submit"
                  className="absolute right-1.5 top-1/2 -translate-y-1/2 rounded-lg bg-slate-900 px-3 py-1 text-[11px] font-bold text-white hover:bg-slate-800"
                >
                  Cari
                </button>
              </form>

              <div className="flex items-center gap-2 md:col-span-4">
                <Filter className="h-4 w-4 shrink-0 text-slate-400" />
                <select
                  aria-label="Filter berdasarkan Batch"
                  value={selectedBatchId}
                  onChange={(e) => {
                    setSelectedBatchId(e.target.value);
                    setPage(1);
                  }}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-800 outline-none focus:border-vinix-navy"
                >
                  <option value="">Semua Batch Unggahan</option>
                  {batches.map((b) => (
                    <option key={b.id_batch} value={b.id_batch}>
                      Batch #{b.id_batch} — {b.nama_file} ({b.total_baris} baris)
                    </option>
                  ))}
                </select>
              </div>

              <div className="flex items-center justify-end gap-2 md:col-span-2">
                <button
                  type="button"
                  onClick={handleResetFilters}
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-bold text-slate-600 hover:bg-slate-100"
                >
                  Reset Filter
                </button>
              </div>
            </div>

            {/* Filter Cepat Kelas Verdict */}
            <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3">
              <button
                type="button"
                onClick={() => {
                  setSelectedVerdict("");
                  setPage(1);
                }}
                className={`rounded-full border px-3 py-1 text-xs font-bold transition ${
                  selectedVerdict === ""
                    ? "border-slate-900 bg-slate-900 text-white"
                    : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
                }`}
              >
                Semua Verdict ({totalContextCount})
              </button>

              {CLASS_LABELS.map((lbl) => {
                const count = resultsData.context_verdict_counts?.[lbl] || 0;
                const active = selectedVerdict === lbl;
                return (
                  <button
                    key={lbl}
                    type="button"
                    onClick={() => {
                      setSelectedVerdict(active ? "" : lbl);
                      setPage(1);
                    }}
                    className={`rounded-full border px-3 py-1 text-xs font-bold transition ${
                      active
                        ? "border-vinix-navy bg-vinix-navy text-amber-300 shadow-sm"
                        : `${VERDICT_META[lbl].badgeClass} hover:opacity-85`
                    }`}
                  >
                    {lbl} ({count})
                  </button>
                );
              })}
            </div>
          </div>

          {/* Tabel Kandidat */}
          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-900 text-[11px] font-bold uppercase tracking-wider text-slate-200">
                  <tr>
                    <th className="px-4 py-3.5">ID & Nama Kandidat</th>
                    <th className="px-3 py-3.5">Instansi & Jurusan</th>
                    <th className="px-3 py-3.5">IPK</th>
                    <th className="px-3 py-3.5">Rata2 M1–M9</th>
                    <th className="px-4 py-3.5">Verdict Kesiapan</th>
                    <th className="px-4 py-3.5">Posterior Tertinggi</th>
                    <th className="px-4 py-3.5 text-right">Tindakan</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200">
                  {loading ? (
                    <tr>
                      <td colSpan={7} className="py-12 text-center text-slate-500">
                        <RefreshCw className="mx-auto mb-2 h-5 w-5 animate-spin text-amber-600" />
                        Memuat data klasifikasi kandidat...
                      </td>
                    </tr>
                  ) : resultsData.items.length === 0 ? (
                    <tr>
                      <td colSpan={7} className="py-12 text-center text-slate-500">
                        Tidak ditemukan data kandidat yang sesuai dengan filter pencarian saat ini.
                      </td>
                    </tr>
                  ) : (
                    resultsData.items.map((item) => {
                      const h = item.hasil_klasifikasi || {};
                      const verdict = h.verdict_kesiapan || "Siap Masuk Industri";
                      const vMeta = VERDICT_META[verdict] || VERDICT_META["Siap Masuk Industri"];
                      const sumM =
                        Number(item.skor_m1 || 0) +
                        Number(item.skor_m2 || 0) +
                        Number(item.skor_m3 || 0) +
                        Number(item.skor_m4 || 0) +
                        Number(item.skor_m5 || 0) +
                        Number(item.skor_m6 || 0) +
                        Number(item.skor_m7 || 0) +
                        Number(item.skor_m8 || 0) +
                        Number(item.skor_m9 || 0);

                      return (
                        <tr key={item.id_asesmen} className="transition hover:bg-slate-50">
                          <td className="px-4 py-3">
                            <p className="font-bold text-slate-900">{item.nama_kandidat}</p>
                            <p className="text-[11px] text-slate-500">
                              #{item.id_asesmen} • Batch #{item.id_batch}
                            </p>
                          </td>
                          <td className="px-3 py-3">
                            <p className="font-semibold text-slate-800">
                              {item.asal_instansi || "-"}
                            </p>
                            <p className="text-[11px] text-slate-500">{item.jurusan || "-"}</p>
                          </td>
                          <td className="px-3 py-3 font-mono font-bold text-slate-800">
                            {item.ipk?.toFixed(2) ?? "-"}
                          </td>
                          <td className="px-3 py-3 font-mono text-slate-700">
                            {(sumM / 9).toFixed(1)}
                            <span className="ml-1 text-[10px] text-slate-400">
                              (Σ {sumM.toFixed(0)})
                            </span>
                          </td>
                          <td className="px-4 py-3">
                            <span
                              className={`inline-flex rounded-full border px-2.5 py-0.5 text-[11px] font-bold ${vMeta.badgeClass}`}
                            >
                              {verdict}
                            </span>
                          </td>
                          <td className="px-4 py-3">
                            <div className="flex items-center gap-2">
                              <div className="h-1.5 w-16 overflow-hidden rounded-full bg-slate-200">
                                <div
                                  className={`h-full rounded-full ${vMeta.barClass}`}
                                  style={{ width: `${Math.min((h.confidence || 0) * 100, 100)}%` }}
                                />
                              </div>
                              <span className="font-mono font-bold text-slate-900">
                                {formatPercent(h.confidence, 2)}
                              </span>
                            </div>
                          </td>
                          <td className="px-4 py-3 text-right">
                            <div className="inline-flex items-center gap-1.5">
                              <button
                                type="button"
                                onClick={() => setDetailCandidate(item)}
                                className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-bold text-vinix-navy hover:bg-slate-100"
                              >
                                <Eye className="h-3.5 w-3.5" />
                                Detail
                              </button>
                              <button
                                type="button"
                                onClick={() => handleDeleteCandidate(item)}
                                className="rounded-lg border border-rose-200 bg-rose-50 p-1.5 text-rose-600 hover:bg-rose-100"
                                title="Hapus kandidat"
                              >
                                <Trash2 className="h-3.5 w-3.5" />
                              </button>
                            </div>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>

            {/* Navigasi Halaman */}
            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 bg-slate-50 px-4 py-3 text-xs text-slate-600">
              <span>
                Menampilkan halaman <strong>{resultsData.pagination.page}</strong> dari{" "}
                <strong>{resultsData.pagination.total_pages}</strong> (Total{" "}
                <strong>{resultsData.pagination.total_items}</strong> kandidat)
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(p - 1, 1))}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 font-bold text-slate-700 disabled:opacity-40"
                >
                  <ChevronLeft className="h-3.5 w-3.5" />
                  Sebelumnya
                </button>
                <button
                  type="button"
                  disabled={page >= resultsData.pagination.total_pages}
                  onClick={() => setPage((p) => p + 1)}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 font-bold text-slate-700 disabled:opacity-40"
                >
                  Berikutnya
                  <ChevronRight className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          </div>
        </div>
      ) : (
        /* Sub-Tab: Riwayat Batch Unggahan */
        <div className="grid grid-cols-1 gap-4">
          {batches.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-slate-300 bg-white py-14 text-center">
              <FileSpreadsheet className="mx-auto h-10 w-10 text-slate-300" />
              <p className="mt-2 text-sm font-bold text-slate-600">
                Belum ada berkas batch yang diunggah.
              </p>
            </div>
          ) : (
            batches.map((b) => {
              const vc = b.verdict_counts || {};
              return (
                <div
                  key={b.id_batch}
                  className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
                >
                  <div className="flex flex-wrap items-start justify-between gap-4">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="rounded-md bg-vinix-navy px-2 py-0.5 font-mono text-xs font-bold text-amber-400">
                          Batch #{b.id_batch}
                        </span>
                        <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-bold uppercase text-emerald-700 border border-emerald-200">
                          {b.status_proses}
                        </span>
                      </div>
                      <h3 className="mt-1.5 text-base font-extrabold text-slate-900">
                        {b.nama_file}
                      </h3>
                      <p className="mt-0.5 text-xs text-slate-500">
                        Diunggah oleh <strong>{b.nama_admin || "Admin"}</strong> pada{" "}
                        {formatDateTimeID(b.uploaded_at)} • Total{" "}
                        <strong>{b.total_baris} kandidat</strong>
                      </p>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        onClick={() => {
                          setSelectedBatchId(String(b.id_batch));
                          setSubTab("candidates");
                          setPage(1);
                        }}
                        className="rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-bold text-slate-800 hover:bg-slate-50"
                      >
                        Lihat Kandidat
                      </button>
                      <button
                        type="button"
                        onClick={() => handleExport("xlsx", b.id_batch)}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-3.5 py-2 text-xs font-bold text-white hover:bg-emerald-700"
                      >
                        <Download className="h-3.5 w-3.5" />
                        Unduh .XLSX
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeleteBatch(b)}
                        className="inline-flex items-center gap-1.5 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-bold text-rose-700 hover:bg-rose-100"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                        Hapus Batch
                      </button>
                    </div>
                  </div>

                  {/* Bar Proporsi Verdict Batch */}
                  <div className="mt-4 flex flex-wrap gap-2">
                    {CLASS_LABELS.map((lbl) => (
                      <span
                        key={lbl}
                        className={`rounded-lg border px-3 py-1 text-xs font-bold ${VERDICT_META[lbl].badgeClass}`}
                      >
                        {lbl}: {vc[lbl] || 0}
                      </span>
                    ))}
                  </div>
                </div>
              );
            })
          )}
        </div>
      )}

      <CandidateDetailModal
        candidate={detailCandidate}
        onClose={() => setDetailCandidate(null)}
      />
    </div>
  );
}
