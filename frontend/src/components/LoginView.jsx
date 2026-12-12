import React, { useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  Award,
  CheckCircle2,
  Cpu,
  Database,
  Eye,
  EyeOff,
  KeyRound,
  Lock,
  Mail,
  ShieldCheck,
} from "lucide-react";
import { apiClient } from "../services/api";

export default function LoginView({ onLoginSuccess }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [healthInfo, setHealthInfo] = useState(null);

  useEffect(() => {
    let active = true;
    apiClient
      .checkHealth()
      .then((res) => {
        if (active) setHealthInfo(res);
      })
      .catch(() => {
        if (active) setHealthInfo(null);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleQuickFill = () => {
    setEmail("admin@vinix7.id");
    setPassword("AdminVinix7!");
    setErrorMsg("");
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErrorMsg("");
    setLoading(true);
    try {
      const res = await apiClient.login(email.trim(), password);
      onLoginSuccess(res.access_token, res.admin);
    } catch (err) {
      setErrorMsg(
        err.message || "Gagal memverifikasi kredensial. Pastikan email dan kata sandi benar."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col bg-slate-950 lg:flex-row">
      {/* Panel Kiri: Identitas Sistem PT Vinix Seven Aurum */}
      <div className="relative flex flex-col justify-between overflow-hidden bg-gradient-to-br from-vinix-navy via-vinix-slate to-slate-900 p-8 text-white lg:w-7/12 lg:p-14">
        <div className="pointer-events-none absolute -left-24 -top-24 h-96 w-96 rounded-full bg-amber-500/10 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-24 right-0 h-96 w-96 rounded-full bg-blue-500/10 blur-3xl" />

        <div className="relative z-10">
          <div className="inline-flex items-center gap-3.5 rounded-2xl border border-white/10 bg-white/5 px-4 py-2.5 backdrop-blur-md">
            <div className="flex h-10 shrink-0 items-center justify-center rounded-xl bg-white px-3 shadow-lg">
              <img
                src="/vinix7-logo.png"
                alt="Logo VINIX7"
                className="h-4 w-auto object-contain"
              />
            </div>
            <div>
              <p className="text-xs font-bold uppercase tracking-widest text-amber-400">
                PT Vinix Seven Aurum
              </p>
              <p className="text-sm font-semibold text-slate-200">
                Career Readiness Intelligence Portal
              </p>
            </div>
          </div>

          <h1 className="mt-10 max-w-xl text-3xl font-extrabold leading-tight tracking-tight text-white sm:text-4xl">
            Sistem Klasifikasi Tingkat Kesiapan Karir Berbasis{" "}
            <span className="bg-gradient-to-r from-amber-300 to-amber-500 bg-clip-text text-transparent">
              Algoritma Naive Bayes
            </span>
          </h1>

          <p className="mt-4 max-w-xl text-sm leading-relaxed text-slate-300 sm:text-base">
            Platform administrasi analitik talenta untuk mengevaluasi 9 dimensi metrik asesmen
            (M1–M9), nilai kerja, gaya kerja, serta gaya kognitif peserta secara otomatis ke dalam 4
            kategori kesiapan industri.
          </p>

          <div className="mt-8 grid max-w-xl grid-cols-1 gap-3.5 sm:grid-cols-2">
            <div className="rounded-xl border border-white/10 bg-white/5 p-4">
              <div className="flex items-center gap-2 text-amber-400">
                <Cpu className="h-4 w-4" />
                <span className="text-xs font-bold uppercase tracking-wider">
                  Hybrid Naive Bayes (KDD)
                </span>
              </div>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-300">
                Menggabungkan GaussianNB (fitur numerik IPK & M1–M9) serta CategoricalNB dengan
                Laplace Smoothing pada atribut psikometrik.
              </p>
            </div>

            <div className="rounded-xl border border-white/10 bg-white/5 p-4">
              <div className="flex items-center gap-2 text-emerald-400">
                <Award className="h-4 w-4" />
                <span className="text-xs font-bold uppercase tracking-wider">
                  Pemrosesan Batch Instan
                </span>
              </div>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-300">
                Unggah berkas Excel peserta (.xlsx/.xls), validasi otomatis struktur kolom, dan
                ekspor laporan probabilitas posterior lengkap.
              </p>
            </div>
          </div>
        </div>

        {/* Status Koneksi Backend */}
        <div className="relative z-10 mt-10 flex flex-wrap items-center justify-between gap-4 border-t border-white/10 pt-6 text-xs text-slate-400">
          <div className="flex items-center gap-2">
            <Database className="h-4 w-4 text-amber-400" />
            {healthInfo ? (
              <span className="inline-flex items-center gap-1.5 text-emerald-300">
                <CheckCircle2 className="h-3.5 w-3.5" />
                API Aktif ({healthInfo.database_dialect?.toUpperCase()}) • Akurasi Uji Model:{" "}
                <strong>{((healthInfo.model_accuracy || 0) * 100).toFixed(2)}%</strong>
              </span>
            ) : (
              <span>Menghubungkan ke layanan REST API Flask...</span>
            )}
          </div>
          <span>© 2026 PT Vinix Seven Aurum (VINIX7)</span>
        </div>
      </div>

      {/* Panel Kanan: Form Login Administrator */}
      <div className="flex flex-1 items-center justify-center bg-slate-50 p-6 sm:p-12">
        <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 shadow-xl">
          <div className="flex items-center gap-2.5 text-xs font-bold uppercase tracking-wider text-amber-600">
            <ShieldCheck className="h-4 w-4" />
            <span>Portal Otentikasi Web Admin</span>
          </div>
          <h2 className="mt-2 text-2xl font-extrabold text-slate-900">Masuk ke Dashboard</h2>
          <p className="mt-1 text-sm text-slate-500">
            Masukkan email dan kata sandi Administrator VINIX7 untuk melanjutkan.
          </p>

          {/* Pesan Kesalahan Login (Sesuai Flowchart Sistem) */}
          {errorMsg && (
            <div
              role="alert"
              className="mt-5 flex items-start gap-3 rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-xs font-medium text-rose-800"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
              <div>
                <p className="font-bold text-rose-900">Otentikasi Gagal</p>
                <p className="mt-0.5 leading-relaxed">{errorMsg}</p>
              </div>
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label
                htmlFor="admin-email"
                className="block text-xs font-bold uppercase tracking-wider text-slate-700"
              >
                Email Administrator
              </label>
              <div className="relative mt-1.5">
                <Mail className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <input
                  id="admin-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="admin@vinix7.id"
                  className="w-full rounded-xl border border-slate-300 bg-white py-2.5 pl-10 pr-4 text-sm text-slate-900 outline-none transition focus:border-vinix-navy focus:ring-2 focus:ring-vinix-navy/15"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="admin-password"
                className="block text-xs font-bold uppercase tracking-wider text-slate-700"
              >
                Kata Sandi
              </label>
              <div className="relative mt-1.5">
                <Lock className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <input
                  id="admin-password"
                  type={showPassword ? "text" : "password"}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Masukkan kata sandi"
                  className="w-full rounded-xl border border-slate-300 bg-white py-2.5 pl-10 pr-11 text-sm text-slate-900 outline-none transition focus:border-vinix-navy focus:ring-2 focus:ring-vinix-navy/15"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((prev) => !prev)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 rounded p-1 text-slate-400 hover:text-slate-700"
                  aria-label="Tampilkan atau sembunyikan kata sandi"
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-vinix-navy px-5 py-3 text-sm font-bold text-white shadow-lg shadow-slate-900/15 transition hover:bg-vinix-slate disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading ? (
                <span>Memverifikasi Kredensial...</span>
              ) : (
                <>
                  <span>Masuk sebagai Admin</span>
                  <ArrowRight className="h-4 w-4 text-amber-400" />
                </>
              )}
            </button>
          </form>

          {/* Tombol Bantu Kredensial Default */}
          <div className="mt-6 rounded-xl border border-amber-200/80 bg-amber-50/70 p-3.5">
            <div className="flex items-center justify-between gap-2">
              <div className="text-xs text-slate-700">
                <p className="flex items-center gap-1.5 font-bold text-slate-900">
                  <KeyRound className="h-3.5 w-3.5 text-amber-600" />
                  Akun Default Web Admin
                </p>
                <p className="mt-0.5 font-mono text-[11px] text-slate-600">
                  admin@vinix7.id / AdminVinix7!
                </p>
              </div>
              <button
                type="button"
                onClick={handleQuickFill}
                className="shrink-0 rounded-lg border border-amber-300 bg-white px-3 py-1.5 text-xs font-bold text-amber-800 shadow-sm transition hover:bg-amber-100"
              >
                Isi Otomatis
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
