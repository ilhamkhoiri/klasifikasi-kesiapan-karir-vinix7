/**
 * Klien komunikasi HTTP ke REST API Flask PT Vinix Seven Aurum (VINIX7).
 * Mendukung pengembangan lokal (proxy /api) maupun deployment lintas-domain Vercel -> Render.
 */

const RAW_BASE = (import.meta.env.VITE_API_BASE_URL || "").trim().replace(/\/+$/, "");
export const API_BASE_URL = RAW_BASE;

const TOKEN_STORAGE_KEY = "vinix7_admin_jwt";
const ADMIN_STORAGE_KEY = "vinix7_admin_profile";

export function getStoredToken() {
  return localStorage.getItem(TOKEN_STORAGE_KEY) || "";
}

export function getStoredAdmin() {
  try {
    const raw = localStorage.getItem(ADMIN_STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function saveAuthSession(token, admin) {
  localStorage.setItem(TOKEN_STORAGE_KEY, token);
  localStorage.setItem(ADMIN_STORAGE_KEY, JSON.stringify(admin));
}

export function clearAuthSession() {
  localStorage.removeItem(TOKEN_STORAGE_KEY);
  localStorage.removeItem(ADMIN_STORAGE_KEY);
}

let onUnauthorizedCallback = null;
export function registerUnauthorizedHandler(cb) {
  onUnauthorizedCallback = cb;
}

async function apiRequest(path, options = {}) {
  const token = getStoredToken();
  const headers = { ...(options.headers || {}) };

  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  const contentType = response.headers.get("content-type") || "";
  let data = null;
  if (contentType.includes("application/json")) {
    data = await response.json();
  } else {
    const text = await response.text();
    data = { success: response.ok, message: text || response.statusText };
  }

  if (!response.ok) {
    if (response.status === 401 && path !== "/api/auth/login" && onUnauthorizedCallback) {
      clearAuthSession();
      onUnauthorizedCallback();
    }
    const err = new Error(data?.message || "Terjadi gangguan komunikasi dengan server.");
    err.status = response.status;
    err.errorType = data?.error_type || "API_ERROR";
    err.missingColumns = data?.missing_columns || [];
    err.details = data?.details || {};
    throw err;
  }

  return data;
}

export const apiClient = {
  checkHealth: () => apiRequest("/api/health", { method: "GET" }),

  login: (email, password) =>
    apiRequest("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  getMe: () => apiRequest("/api/auth/me", { method: "GET" }),

  logout: () => apiRequest("/api/auth/logout", { method: "POST" }),

  getDashboardStats: () => apiRequest("/api/dashboard/stats", { method: "GET" }),

  getModelEvaluation: () => apiRequest("/api/model/evaluation", { method: "GET" }),

  uploadExcelBatch: (file) => {
    const formData = new FormData();
    formData.append("file", file);
    return apiRequest("/api/batches/upload", {
      method: "POST",
      body: formData,
    });
  },

  loadDemoSampleBatch: () =>
    apiRequest("/api/batches/demo-sample", {
      method: "POST",
    }),

  getBatches: () => apiRequest("/api/batches", { method: "GET" }),

  deleteBatch: (idBatch) =>
    apiRequest(`/api/batches/${idBatch}`, {
      method: "DELETE",
    }),

  getResults: ({ batchId, verdict, search, page = 1, perPage = 15 } = {}) => {
    const params = new URLSearchParams();
    if (batchId) params.set("batch_id", String(batchId));
    if (verdict) params.set("verdict", verdict);
    if (search) params.set("search", search);
    params.set("page", String(page));
    params.set("per_page", String(perPage));
    return apiRequest(`/api/results?${params.toString()}`, { method: "GET" });
  },

  getCandidateDetail: (idAsesmen) =>
    apiRequest(`/api/results/${idAsesmen}`, { method: "GET" }),

  deleteCandidate: (idAsesmen) =>
    apiRequest(`/api/results/${idAsesmen}`, { method: "DELETE" }),

  downloadExportFile: async ({ format = "xlsx", batchId, verdict, search } = {}) => {
    const params = new URLSearchParams();
    params.set("format", format);
    if (batchId) params.set("batch_id", String(batchId));
    if (verdict) params.set("verdict", verdict);
    if (search) params.set("search", search);

    const token = getStoredToken();
    const res = await fetch(`${API_BASE_URL}/api/results/export?${params.toString()}`, {
      method: "GET",
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });

    if (!res.ok) {
      throw new Error("Gagal mengunduh berkas laporan hasil klasifikasi.");
    }

    const blob = await res.blob();
    const disposition = res.headers.get("Content-Disposition") || "";
    const match = disposition.match(/filename="?([^"]+)"?/i);
    const fallbackName = `Laporan_Kesiapan_Karir_VINIX7.${format}`;
    const filename = match ? match[1] : fallbackName;

    const url = window.URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", filename);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },

  downloadTemplate: async () => {
    const res = await fetch(`${API_BASE_URL}/api/template/download`, {
      method: "GET",
    });
    if (!res.ok) {
      throw new Error("Gagal mengunduh template Excel kandidat.");
    }
    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", "Template_Unggahan_Kandidat_VINIX7.xlsx");
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },
};
