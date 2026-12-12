import React, { useRef, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Download,
  Eye,
  FileSpreadsheet,
  FileWarning,
  Play,
  Sparkles,
  TableProperties,
  UploadCloud,
  X,
} from "lucide-react";
import { CLASS_LABELS, VERDICT_META, formatPercent } from "../constants/verdictTheme";
import { apiClient } from "../services/api";
import CandidateDetailModal from "./CandidateDetailModal";

const MAX_MB = 16;

export default function UploadClassifyView({ onBatchProcessed, onOpenBatchInManage }) {
  const fileInputRef = useRef(null);
  const [selectedFile, setSelectedFile] = useState(null);
  const [dragActive, setDragActive] = useState(false);
  const [processing, setProcessing] = useState(false);

  // State pesan error sesuai 2 cabang validasi pada Flowchart Sistem
  const [validationError, setValidationError] = useState(null);
  // State hasil sukses unggahan & klasifikasi
  const [uploadOutcome, setUploadOutcome] = useState(null);
  const [showSchemaGuide, setShowSchemaGuide] = useState(false);
  const [detailCandidate, setDetailCandidate] = useState(null);
  const [exportingFmt, setExportingFmt] = useState("");

  const validateClientSide = (file) => {
    if (!file) return false;
    const lower = file.name.toLowerCase();
    if (!lower.endsWith(".xlsx") && !lower.endsWith(".xls")) {
      setValidationError({
        type: "FORMAT_OR_SIZE_ERROR",
        title: "Pesan Error Format / Ukuran Berkas",
        message: `Ekstensi berkas "${file.name}" tidak valid. Sistem hanya menerima berkas Microsoft Excel (.xlsx atau .xls).`,
        missingColumns: [],
      });
      return false;
    }
    if (file.size === 0) {
      setValidationError({
        type: "FORMAT_OR_SIZE_ERROR",
        title: "Pesan Error Format / Ukuran Berkas",
        message: "Berkas yang dipilih kosong (0 byte).",
        missingColumns: [],
      });
      return false;
    }
    if (file.size > MAX_MB * 1024 * 1024) {
      setValidationError({
        type: "FORMAT_OR_SIZE_ERROR",
        title: "Pesan Error Format / Ukuran Berkas",
        message: `Ukuran berkas (${(file.size / (1024 * 1024)).toFixed(
          2
        )} MB) melebihi batas maksimum ${MAX_MB} MB.`,
        missingColumns: [],
      });
      return false;
    }
    return true;
  };

  const handleSelectFile = (file) => {
    setValidationError(null);
    setUploadOutcome(null);
    if (!file) return;
    if (validateClientSide(file)) {
      setSelectedFile(file);
    } else {
      setSelectedFile(null);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleSelectFile(e.dataTransfer.files[0]);
    }
  };

  const handleProcessUpload = async () => {
    if (!selectedFile) return;
    setProcessing(true);
    setValidationError(null);
    try {
      const res = await apiClient.uploadExcelBatch(selectedFile);
      setUploadOutcome(res);
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
      if (onBatchProcessed) onBatchProcessed();
    } catch (err) {
      const isStructure = err.errorType === "COLUMN_STRUCTURE_ERROR";
      setValidationError({
        type: err.errorType || "FORMAT_OR_SIZE_ERROR",
        title: isStructure
          ? "Pesan Error Struktur Kolom Wajib"
          : "Pesan Error Format / Ukuran Berkas",
        message: err.message,
        missingColumns: err.missingColumns || [],
      });
    } finally {
      setProcessing(false);
    }
  };

  const handleRunDemoBatch = async () => {
    setProcessing(true);
    setValidationError(null);
    setUploadOutcome(null);
    try {
      const res = await apiClient.loadDemoSampleBatch();
      setUploadOutcome(res);
      if (onBatchProcessed) onBatchProcessed();
    } catch (err) {
      setValidationError({
        type: "API_ERROR",
        title: "Gagal Memuat Sampel",
        message: err.message,
        missingColumns: [],
      });
    } finally {
      setProcessing(false);
    }
  };

  const handleExportCurrentBatch = async (format) => {
    if (!uploadOutcome?.batch?.id_batch) return;
    setExportingFmt(format);
    try {
      await apiClient.downloadExportFile({
        format,
        batchId: uploadOutcome.batch.id_batch,
      });
    } catch (err) {
      alert(err.message);
    } finally {
      setExportingFmt("");
    }
  };

  return (
    <div className="space-y-6">
      {/* Header & Tombol Template */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-slate-900">
            Unggah Berkas Excel & Klasifikasi Naive Bayes
          </h1>
          <p className="mt-0.5 text-sm text-slate-500">
            Validasi struktur kolom otomatis, prapemrosesan KDD, dan inferensi probabilitas
            posterior kandidat secara massal.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={() => apiClient.downloadTemplate()}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2 text-xs font-bold text-slate-800 shadow-sm transition hover:bg-slate-50"
          >
            <Download className="h-4 w-4 text-emerald-600" />
            Unduh Template Excel (.xlsx)
          </button>
          <button
            type="button"
            disabled={processing}
            onClick={handleRunDemoBatch}
            className="inline-flex items-center gap-2 rounded-xl border border-amber-400 bg-amber-50 px-4 py-2 text-xs font-bold text-amber-900 shadow-sm transition hover:bg-amber-100 disabled:opacity-60"
          >
            <Sparkles className="h-4 w-4 text-amber-600" />
            Uji Cepat: Sampel 35 Kandidat
          </button>
        </div>
      </div>

      {/* Indikator Tahapan Sesuai Flowchart Sistem */}
      <div className="grid grid-cols-1 gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-4">
        {[
          { step: "01", title: "Pilih Berkas Excel", sub: "Format .xlsx / .xls (Maks 16 MB)" },
          { step: "02", title: "Validasi Struktur", sub: "Cek Identitas, M1–M9 & Psikometrik" },
          { step: "03", title: "Proses Naive Bayes", sub: "Imputasi KDD & Hitung Posterior" },
          { step: "04", title: "Simpan & Ekspor", sub: "Tersimpan ke DB & Unduh .xlsx/.csv" },
        ].map((item) => (
          <div
            key={item.step}
            className="flex items-start gap-3 rounded-xl bg-slate-50/80 p-3 border border-slate-100"
          >
            <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-vinix-navy font-mono text-xs font-bold text-amber-400">
              {item.step}
            </span>
            <div>
              <p className="text-xs font-bold text-slate-900">{item.title}</p>
              <p className="mt-0.5 text-[11px] text-slate-500">{item.sub}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Kotak Pesan Kesalahan Validasi (Format/Ukuran atau Struktur Kolom) */}
      {validationError && (
        <div
          role="alert"
          className="rounded-2xl border border-rose-300 bg-rose-50 p-5 text-rose-950 shadow-sm"
        >
          <div className="flex items-start justify-between gap-3">
            <div className="flex items-start gap-3">
              {validationError.type === "COLUMN_STRUCTURE_ERROR" ? (
                <TableProperties className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
              ) : (
                <FileWarning className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
              )}
              <div>
                <h3 className="text-sm font-extrabold text-rose-900">{validationError.title}</h3>
                <p className="mt-1 text-xs leading-relaxed text-rose-800">
                  {validationError.message}
                </p>
                {validationError.missingColumns?.length > 0 && (
                  <div className="mt-3">
                    <p className="text-[11px] font-bold uppercase tracking-wider text-rose-700">
                      Kolom Wajib yang Belum Ditemukan:
                    </p>
                    <div className="mt-1.5 flex flex-wrap gap-1.5">
                      {validationError.missingColumns.map((col) => (
                        <span
                          key={col}
                          className="rounded-md border border-rose-300 bg-white px-2.5 py-1 font-mono text-[11px] font-bold text-rose-800"
                        >
                          {col}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
            <button
              type="button"
              onClick={() => setValidationError(null)}
              className="rounded-lg p-1 text-rose-500 hover:bg-rose-100 hover:text-rose-800"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}

      {/* Zona Drag & Drop Unggah Berkas Excel */}
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={(e) => {
            e.preventDefault();
            setDragActive(false);
          }}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
          className={`flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed p-10 text-center transition ${
            dragActive
              ? "border-amber-500 bg-amber-50/50"
              : "border-slate-300 bg-slate-50/60 hover:border-vinix-navy hover:bg-slate-50"
          }`}
        >
          <input
            ref={fileInputRef}
            id="excel-file-input"
            type="file"
            accept=".xlsx,.xls"
            onChange={(e) => handleSelectFile(e.target.files?.[0] || null)}
            className="hidden"
          />

          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-vinix-navy text-amber-400 shadow-md">
            <UploadCloud className="h-7 w-7" />
          </div>

          <h3 className="mt-4 text-base font-bold text-slate-900">
            Seret & Lepas Berkas Excel Asesmen di Sini, atau Klik untuk Memilih
          </h3>
          <p className="mt-1 max-w-lg text-xs text-slate-500">
            Mendukung format asli ekspor platform PT Vinix Seven Aurum (
            <span className="font-semibold text-slate-700">.xlsx</span> /{" "}
            <span className="font-semibold text-slate-700">.xls</span>, maks. {MAX_MB} MB) maupun
            format Template Kandidat VINIX7.
          </p>
        </div>

        {/* Panel Berkas Terpilih & Tombol Eksekusi Klasifikasi */}
        {selectedFile && (
          <div className="mt-4 flex flex-wrap items-center justify-between gap-4 rounded-xl border border-emerald-200 bg-emerald-50/60 p-4">
            <div className="flex items-center gap-3">
              <FileSpreadsheet className="h-8 w-8 text-emerald-600" />
              <div>
                <p className="text-sm font-bold text-slate-900">{selectedFile.name}</p>
                <p className="text-xs text-slate-600">
                  Ukuran: {(selectedFile.size / 1024).toFixed(1)} KB • Siap divalidasi &
                  diklasifikasikan
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2.5">
              <button
                type="button"
                onClick={() => {
                  setSelectedFile(null);
                  if (fileInputRef.current) fileInputRef.current.value = "";
                }}
                className="rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-bold text-slate-700 hover:bg-slate-50"
              >
                Batal
              </button>
              <button
                type="button"
                disabled={processing}
                onClick={handleProcessUpload}
                className="inline-flex items-center gap-2 rounded-xl bg-vinix-navy px-5 py-2.5 text-xs font-bold text-white shadow-md transition hover:bg-vinix-slate disabled:opacity-60"
              >
                <Play className="h-4 w-4 text-amber-400" />
                {processing ? "Memproses Klasifikasi Naive Bayes..." : "Jalankan Klasifikasi Batch"}
              </button>
            </div>
          </div>
        )}

        {/* Panduan Struktur Kolom Wajib */}
        <div className="mt-4 border-t border-slate-100 pt-4">
          <button
            type="button"
            onClick={() => setShowSchemaGuide((prev) => !prev)}
            className="flex w-full items-center justify-between text-left text-xs font-bold text-slate-700 hover:text-vinix-navy"
          >
            <span className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-amber-500" />
              Lihat Spesifikasi Kolom Wajib Berkas Excel (Identitas, Skor M1–M9 & Atribut Pendukung)
            </span>
            {showSchemaGuide ? (
              <ChevronUp className="h-4 w-4" />
            ) : (
              <ChevronDown className="h-4 w-4" />
            )}
          </button>

          {showSchemaGuide && (
            <div className="mt-3 grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs sm:grid-cols-3">
              <div>
                <p className="font-bold text-slate-900">1. Identitas Peserta</p>
                <ul className="mt-1.5 space-y-1 text-slate-600">
                  <li>
                    • <strong>Nama Lengkap</strong> (Wajib)
                  </li>
                  <li>• Email Kandidat (Opsional)</li>
                  <li>• Perguruan Tinggi / Instansi (Opsional)</li>
                  <li>• Program Studi / Jurusan (Opsional)</li>
                  <li>• IPK [0.00–4.00] (Diimputasi jika kosong)</li>
                </ul>
              </div>
              <div>
                <p className="font-bold text-slate-900">2. Metrik Asesmen (Wajib Numerik)</p>
                <ul className="mt-1.5 space-y-1 text-slate-600">
                  <li>• Skor M1 (Background) & Skor M2 (Skills)</li>
                  <li>• Skor M3 (Industry) & Skor M4 (Interest)</li>
                  <li>• Skor M5 (Compass) & Skor M6 (Company)</li>
                  <li>• Skor M7 (Branding) & Skor M8 (Ambisi)</li>
                  <li>• Skor M9 (Resiliensi)</li>
                </ul>
              </div>
              <div>
                <p className="font-bold text-slate-900">3. Atribut Psikometrik (Wajib)</p>
                <ul className="mt-1.5 space-y-1 text-slate-600">
                  <li>
                    • <strong>Work Values</strong> (misal: <em>growth, salary, wlb</em>)
                  </li>
                  <li>
                    • <strong>Work Style</strong> (<em>flex / big / small / solo</em>)
                  </li>
                  <li>
                    • <strong>Cognitive Style</strong> (
                    <em>analytical / creative / social / strategic</em>)
                  </li>
                </ul>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Notifikasi Sukses & Tabel Pratinjau Hasil Klasifikasi (Sesuai Flowchart Sistem) */}
      {uploadOutcome && (
        <div className="space-y-5 rounded-2xl border border-emerald-300 bg-white p-6 shadow-md">
          <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-200 pb-5">
            <div className="flex items-start gap-3">
              <div className="rounded-xl bg-emerald-100 p-2.5 text-emerald-700">
                <CheckCircle2 className="h-6 w-6" />
              </div>
              <div>
                <span className="text-xs font-bold uppercase tracking-wider text-emerald-700">
                  Notifikasi Klasifikasi Berhasil • Batch #{uploadOutcome.batch?.id_batch}
                </span>
                <h3 className="mt-0.5 text-lg font-extrabold text-slate-900">
                  {uploadOutcome.message}
                </h3>
                <p className="mt-0.5 text-xs text-slate-500">
                  Seluruh probabilitas posterior telah disimpan ke tabel{" "}
                  <code className="rounded bg-slate-100 px-1 py-0.5">kandidat_asesmen</code> dan{" "}
                  <code className="rounded bg-slate-100 px-1 py-0.5">hasil_klasifikasi</code>.
                </p>
              </div>
            </div>

            {/* Aksi Ekspor Laporan Hasil (.xlsx / .csv) */}
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                disabled={Boolean(exportingFmt)}
                onClick={() => handleExportCurrentBatch("xlsx")}
                className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-3.5 py-2 text-xs font-bold text-white shadow-sm transition hover:bg-emerald-700 disabled:opacity-60"
              >
                <Download className="h-3.5 w-3.5" />
                {exportingFmt === "xlsx" ? "Mengunduh..." : "Unduh Laporan (.xlsx)"}
              </button>
              <button
                type="button"
                disabled={Boolean(exportingFmt)}
                onClick={() => handleExportCurrentBatch("csv")}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-bold text-slate-800 transition hover:bg-slate-50 disabled:opacity-60"
              >
                <Download className="h-3.5 w-3.5 text-slate-600" />
                {exportingFmt === "csv" ? "Mengunduh..." : "Unduh CSV (.csv)"}
              </button>
              <button
                type="button"
                onClick={() => onOpenBatchInManage(uploadOutcome.batch.id_batch)}
                className="rounded-xl bg-vinix-navy px-3.5 py-2 text-xs font-bold text-amber-300 transition hover:bg-vinix-slate"
              >
                Kelola Batch Ini →
              </button>
            </div>
          </div>

          {/* Ringkasan 4 Kelas pada Batch Ini */}
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {CLASS_LABELS.map((lbl) => {
              const cnt = uploadOutcome.verdict_counts?.[lbl] || 0;
              const meta = VERDICT_META[lbl];
              return (
                <div key={lbl} className={`rounded-xl border p-3.5 ${meta.softBg}`}>
                  <p className="text-xs font-semibold text-slate-700">{lbl}</p>
                  <p className="mt-1 text-2xl font-extrabold text-slate-900">{cnt}</p>
                </div>
              );
            })}
          </div>

          {/* Tabel Data Hasil Klasifikasi Batch */}
          <div className="overflow-x-auto rounded-xl border border-slate-200">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-900 text-[11px] font-bold uppercase tracking-wider text-slate-200">
                <tr>
                  <th className="px-4 py-3">Kandidat & Instansi</th>
                  <th className="px-3 py-3">IPK</th>
                  <th className="px-3 py-3">Gaya Kerja & Kognitif</th>
                  <th className="px-4 py-3">Verdict Kesiapan</th>
                  <th className="px-4 py-3">Probabilitas Posterior</th>
                  <th className="px-4 py-3 text-right">Detail</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 bg-white">
                {(uploadOutcome.results_preview || []).slice(0, 20).map((row) => {
                  const h = row.hasil_klasifikasi || {};
                  const v = h.verdict_kesiapan || "Siap Masuk Industri";
                  const meta = VERDICT_META[v] || VERDICT_META["Siap Masuk Industri"];
                  return (
                    <tr key={row.id_asesmen} className="hover:bg-slate-50">
                      <td className="px-4 py-3">
                        <p className="font-bold text-slate-900">{row.nama_kandidat}</p>
                        <p className="text-[11px] text-slate-500">
                          {row.asal_instansi || "-"} • {row.jurusan || "-"}
                        </p>
                      </td>
                      <td className="px-3 py-3 font-mono font-semibold text-slate-800">
                        {row.ipk?.toFixed(2) ?? "-"}
                      </td>
                      <td className="px-3 py-3 capitalize text-slate-700">
                        {row.work_style} / {row.cognitive_style}
                      </td>
                      <td className="px-4 py-3">
                        <span
                          className={`inline-flex rounded-full border px-2.5 py-0.5 text-[11px] font-bold ${meta.badgeClass}`}
                        >
                          {v}
                        </span>
                      </td>
                      <td className="px-4 py-3 font-mono font-bold text-slate-800">
                        {formatPercent(h.confidence, 2)}
                      </td>
                      <td className="px-4 py-3 text-right">
                        <button
                          type="button"
                          onClick={() => setDetailCandidate(row)}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-bold text-vinix-navy hover:bg-slate-100"
                        >
                          <Eye className="h-3.5 w-3.5" />
                          Rincian
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <CandidateDetailModal
        candidate={detailCandidate}
        onClose={() => setDetailCandidate(null)}
      />
    </div>
  );
}
