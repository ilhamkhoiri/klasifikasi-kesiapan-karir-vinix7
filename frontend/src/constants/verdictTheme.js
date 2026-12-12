/**
 * Konfigurasi warna semantik, lencana status, dan deskripsi untuk 4 Kelas Verdict Kesiapan Karir
 * serta 9 Dimensi Metrik Asesmen Platform PT Vinix Seven Aurum (VINIX7).
 */

export const CLASS_LABELS = [
  "Sangat Siap",
  "Siap Masuk Industri",
  "Hampir Siap",
  "Perlu Persiapan",
];

export const VERDICT_META = {
  "Sangat Siap": {
    badgeClass: "bg-emerald-50 text-emerald-800 border-emerald-200 ring-emerald-500/20",
    dotClass: "bg-emerald-500",
    barClass: "bg-emerald-500",
    softBg: "bg-emerald-50/70 border-emerald-200",
    hex: "#10B981",
    probKey: "prob_sangat_siap",
    shortDesc: "Kompetensi teknis, kesiapan mental, dan arah karir sangat matang untuk terjun langsung ke industri.",
  },
  "Siap Masuk Industri": {
    badgeClass: "bg-blue-50 text-blue-800 border-blue-200 ring-blue-500/20",
    dotClass: "bg-blue-600",
    barClass: "bg-blue-600",
    softBg: "bg-blue-50/70 border-blue-200",
    hex: "#2563EB",
    probKey: "prob_siap_industri",
    shortDesc: "Memiliki fondasi keahlian dan pemahaman industri yang memadai untuk memulai karir profesional.",
  },
  "Hampir Siap": {
    badgeClass: "bg-amber-50 text-amber-800 border-amber-200 ring-amber-500/20",
    dotClass: "bg-amber-500",
    barClass: "bg-amber-500",
    softBg: "bg-amber-50/70 border-amber-200",
    hex: "#F59E0B",
    probKey: "prob_hampir_siap",
    shortDesc: "Potensi baik namun memerlukan penguatan pada personal branding, portofolio, atau pemetaan karir.",
  },
  "Perlu Persiapan": {
    badgeClass: "bg-rose-50 text-rose-800 border-rose-200 ring-rose-500/20",
    dotClass: "bg-rose-500",
    barClass: "bg-rose-500",
    softBg: "bg-rose-50/70 border-rose-200",
    hex: "#F43F5E",
    probKey: "prob_perlu_persiapan",
    shortDesc: "Membutuhkan pembinaan intensif pada keterampilan dasar, resiliensi, dan eksplorasi karir.",
  },
};

export const METRIC_DEFINITIONS = [
  { key: "skor_m1", code: "M1", name: "Background", max: 10 },
  { key: "skor_m2", code: "M2", name: "Skills", max: 15 },
  { key: "skor_m3", code: "M3", name: "Industry", max: 10 },
  { key: "skor_m4", code: "M4", name: "Interest", max: 15 },
  { key: "skor_m5", code: "M5", name: "Compass", max: 10 },
  { key: "skor_m6", code: "M6", name: "Company", max: 10 },
  { key: "skor_m7", code: "M7", name: "Branding", max: 10 },
  { key: "skor_m8", code: "M8", name: "Ambisi", max: 10 },
  { key: "skor_m9", code: "M9", name: "Resiliensi", max: 10 },
];

export const WORK_STYLE_LABELS = {
  flex: "Flexible / Hybrid",
  big: "Big Corporate",
  small: "Startup / Agile Team",
  solo: "Independent / Solo",
};

export const COGNITIVE_STYLE_LABELS = {
  analytical: "Analytical Thinker",
  creative: "Creative Explorer",
  social: "Social Collaborator",
  strategic: "Strategic Planner",
};

export function formatDateTimeID(isoStr) {
  if (!isoStr) return "-";
  try {
    const dt = new Date(isoStr);
    return new Intl.DateTimeFormat("id-ID", {
      day: "2-digit",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }).format(dt);
  } catch {
    return isoStr;
  }
}

export function formatPercent(probDecimal, digits = 2) {
  const num = Number(probDecimal ?? 0) * 100;
  return `${num.toFixed(digits)}%`;
}
