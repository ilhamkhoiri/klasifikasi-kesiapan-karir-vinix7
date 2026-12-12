import React, { useEffect, useState } from "react";
import {
  Award,
  BarChart3,
  FolderKanban,
  LogOut,
  Menu,
  ShieldCheck,
  UploadCloud,
  X,
} from "lucide-react";
import DashboardView from "./components/DashboardView";
import LoginView from "./components/LoginView";
import ManageResultsView from "./components/ManageResultsView";
import ModelEvaluationView from "./components/ModelEvaluationView";
import UploadClassifyView from "./components/UploadClassifyView";
import {
  apiClient,
  clearAuthSession,
  getStoredAdmin,
  getStoredToken,
  registerUnauthorizedHandler,
  saveAuthSession,
} from "./services/api";

const NAV_ITEMS = [
  {
    id: "dashboard",
    label: "Dashboard Statistik",
    icon: BarChart3,
  },
  {
    id: "upload",
    label: "Unggah & Klasifikasi Excel",
    icon: UploadCloud,
  },
  {
    id: "results",
    label: "Kelola & Ekspor Hasil",
    icon: FolderKanban,
  },
  {
    id: "evaluation",
    label: "Evaluasi Model KDD",
    icon: Award,
  },
];

export default function App() {
  const [token, setToken] = useState(() => getStoredToken());
  const [admin, setAdmin] = useState(() => getStoredAdmin());
  const [activeTab, setActiveTab] = useState("dashboard");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [focusBatchId, setFocusBatchId] = useState(null);
  const [refreshCounter, setRefreshCounter] = useState(0);

  useEffect(() => {
    registerUnauthorizedHandler(() => {
      setToken("");
      setAdmin(null);
    });
  }, []);

  useEffect(() => {
    if (!token) return;
    apiClient
      .getMe()
      .then((res) => {
        if (res?.admin) {
          setAdmin(res.admin);
          saveAuthSession(token, res.admin);
        }
      })
      .catch(() => {
        clearAuthSession();
        setToken("");
        setAdmin(null);
      });
  }, [token]);

  const handleLoginSuccess = (newToken, adminProfile) => {
    saveAuthSession(newToken, adminProfile);
    setToken(newToken);
    setAdmin(adminProfile);
    setActiveTab("dashboard");
  };

  const handleLogout = async () => {
    try {
      await apiClient.logout();
    } catch {
      // Tetap lanjutkan pembersihan sesi lokal
    } finally {
      clearAuthSession();
      setToken("");
      setAdmin(null);
    }
  };

  const handleOpenBatchInManage = (batchId) => {
    setFocusBatchId(batchId);
    setActiveTab("results");
  };

  if (!token) {
    return <LoginView onLoginSuccess={handleLoginSuccess} />;
  }

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Sidebar Desktop */}
      <aside className="hidden w-72 shrink-0 flex-col justify-between bg-vinix-navy text-white lg:flex">
        <div>
          <div className="flex items-center gap-3 border-b border-white/10 px-5 py-6">
            <div className="flex h-10 shrink-0 items-center justify-center rounded-xl bg-white px-2.5 shadow-md ring-1 ring-white/20">
              <img
                src="/vinix7-logo.png"
                alt="Logo VINIX7"
                className="h-4 w-auto object-contain"
              />
            </div>
            <div className="min-w-0">
              <p className="truncate text-xs font-extrabold uppercase tracking-wider text-amber-400">
                VINIX7 Web Admin
              </p>
              <p className="truncate text-xs text-slate-300">Klasifikasi Kesiapan Karir</p>
            </div>
          </div>

          <nav className="mt-6 space-y-1.5 px-4">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setActiveTab(item.id)}
                  className={`flex w-full items-center gap-3 rounded-xl px-4 py-3 text-left text-xs font-bold transition ${
                    isActive
                      ? "bg-amber-400 text-slate-950 shadow-md shadow-amber-500/10"
                      : "text-slate-300 hover:bg-white/10 hover:text-white"
                  }`}
                >
                  <Icon className={`h-4 w-4 ${isActive ? "text-slate-950" : "text-amber-400"}`} />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>
        </div>

        {/* Profil Admin & Tombol Logout */}
        <div className="border-t border-white/10 p-4">
          <div className="rounded-xl bg-white/5 p-3.5">
            <div className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-wider text-amber-400">
              <ShieldCheck className="h-3.5 w-3.5" />
              <span>Sesi Administrator Aktif</span>
            </div>
            <p className="mt-1 truncate text-sm font-bold text-white">
              {admin?.nama_lengkap || "Administrator VINIX7"}
            </p>
            <p className="truncate text-xs text-slate-400">{admin?.email || "admin@vinix7.id"}</p>

            <button
              type="button"
              onClick={handleLogout}
              className="mt-3 flex w-full items-center justify-center gap-2 rounded-lg border border-rose-400/30 bg-rose-500/15 px-3 py-2 text-xs font-bold text-rose-200 transition hover:bg-rose-500/25 hover:text-white"
            >
              <LogOut className="h-3.5 w-3.5" />
              <span>Logout / Tutup Sesi</span>
            </button>
          </div>
        </div>
      </aside>

      {/* Drawer Mobile */}
      {mobileOpen && (
        <div
          className="fixed inset-0 z-50 bg-slate-950/60 lg:hidden"
          onClick={() => setMobileOpen(false)}
        >
          <div
            className="flex h-full w-72 flex-col justify-between bg-vinix-navy p-5 text-white"
            onClick={(e) => e.stopPropagation()}
          >
            <div>
              <div className="flex items-center justify-between border-b border-white/10 pb-4">
                <div className="flex items-center gap-2.5">
                  <div className="flex h-8 shrink-0 items-center justify-center rounded-lg bg-white px-2 shadow-sm">
                    <img
                      src="/vinix7-logo.png"
                      alt="Logo VINIX7"
                      className="h-3.5 w-auto object-contain"
                    />
                  </div>
                  <span className="text-sm font-extrabold text-amber-400">VINIX7 Web Admin</span>
                </div>
                <button
                  type="button"
                  onClick={() => setMobileOpen(false)}
                  className="rounded-lg p-1 text-slate-300 hover:bg-white/10"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>
              <nav className="mt-5 space-y-1.5">
                {NAV_ITEMS.map((item) => {
                  const Icon = item.icon;
                  const isActive = activeTab === item.id;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => {
                        setActiveTab(item.id);
                        setMobileOpen(false);
                      }}
                      className={`flex w-full items-center gap-3 rounded-xl px-4 py-3 text-left text-xs font-bold ${
                        isActive
                          ? "bg-amber-400 text-slate-950"
                          : "text-slate-300 hover:bg-white/10"
                      }`}
                    >
                      <Icon className="h-4 w-4" />
                      <span>{item.label}</span>
                    </button>
                  );
                })}
              </nav>
            </div>

            <button
              type="button"
              onClick={handleLogout}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-rose-500/20 px-4 py-2.5 text-xs font-bold text-rose-200"
            >
              <LogOut className="h-4 w-4" />
              Logout / Tutup Sesi
            </button>
          </div>
        </div>
      )}

      {/* Area Konten Utama */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Topbar Mobile */}
        <header className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3.5 lg:hidden">
          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="rounded-lg border border-slate-200 p-2 text-slate-700"
            >
              <Menu className="h-5 w-5" />
            </button>
            <img
              src="/vinix7-logo.png"
              alt="Logo VINIX7"
              className="h-4 w-auto object-contain"
            />
            <span className="text-sm font-extrabold text-slate-900">VINIX7 Web Admin</span>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-bold text-rose-700"
          >
            Logout
          </button>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-5 sm:p-8">
          {activeTab === "dashboard" && (
            <DashboardView
              key={`dash-${refreshCounter}`}
              onNavigate={setActiveTab}
              onSelectBatchFilter={handleOpenBatchInManage}
            />
          )}

          {activeTab === "upload" && (
            <UploadClassifyView
              onBatchProcessed={() => setRefreshCounter((c) => c + 1)}
              onOpenBatchInManage={handleOpenBatchInManage}
            />
          )}

          {activeTab === "results" && (
            <ManageResultsView
              initialBatchId={focusBatchId}
              onClearInitialBatch={() => setFocusBatchId(null)}
              onDataMutated={() => setRefreshCounter((c) => c + 1)}
            />
          )}

          {activeTab === "evaluation" && <ModelEvaluationView />}
        </main>
      </div>
    </div>
  );
}
