# Sistem Klasifikasi Tingkat Kesiapan Karir (Web Admin PT Vinix Seven Aurum / VINIX7)

Aplikasi Web Admin berbasis **Knowledge Discovery in Databases (KDD)** dan **Algoritma Hybrid Naive Bayes Classifier** (`GaussianNB` + `CategoricalNB` dengan *Laplace Smoothing*) untuk mengklasifikasikan tingkat kesiapan karir peserta berdasarkan metrik asesmen `M1–M9` serta atribut psikometrik platform **PT Vinix Seven Aurum (VINIX7)**.

---

## 1. Keselarasan Arsitektur dengan Dokumen Perancangan & BAB II

| Komponen Dokumen | Implementasi pada Sistem |
| :--- | :--- |
| **Metodologi KDD (BAB II 2.4)** | `backend/ml/train_kdd_pipeline.py` menjalankan 5 tahap KDD (*Data Selection*, *Preprocessing*, *Transformation*, *Data Mining*, *Evaluation*) pada `dataset/Konsultasi Karir.xlsx` (`2.975 baris × 40 kolom`), mengeksklusi kolom turunan `Total Score` & `Archetype` untuk mencegah *data leakage*. |
| **Algoritma Naive Bayes (BAB II 2.5 & Flowchart Algoritma)** | `backend/ml/hybrid_naive_bayes.py` memadukan `GaussianNB` (`var_smoothing=0.05`) untuk 10 fitur numerik (`ipk`, `skor_m1..skor_m9`) dan `CategoricalNB` (*Laplace Smoothing* `alpha=2.0`) untuk atribut kategorikal (`work_style`, `cognitive_style`, dan 10 indikator nilai kerja `work_values`). |
| **Confusion Matrix 4×4 (BAB II 2.6)** | Evaluasi *Stratified Split* 80:20 menghasilkan **Accuracy 95,29%**, **Weighted F1-Score 95,39%**, dan **Macro F1-Score 86,63%** yang diekspor ke `backend/ml/artifacts/evaluation_metrics.json` dan divisualisasikan pada menu **Evaluasi Model KDD**. |
| **Skema Basis Data (ERD)** | `database/schema.sql` dan `backend/models.py` mengimplementasikan 4 tabel relasional persis sesuai ERD: `admins`, `upload_batches`, `kandidat_asesmen`, dan `hasil_klasifikasi` (`DECIMAL(5,4)` untuk probabilitas `[0.0000, 1.0000]`). |
| **Use Case & Flowchart Sistem** | Autentikasi JWT (`Login` & `Logout`), `Dashboard Statistik`, `Unggah Berkas Excel` (dengan validasi format/ukuran berkas + validasi struktur kolom wajib), `Kelola Data Hasil Klasifikasi`, serta `Ekspor Laporan (.xlsx & .csv)`. |

---

## 2. Struktur Direktori Proyek

```text
├── backend/
│   ├── ml/
│   │   ├── artifacts/              # Model terlatih (.joblib) & metrik evaluasi (.json)
│   │   ├── schema_mapper.py        # Pemetaan & validasi header Excel VINIX7 / ERD
│   │   ├── hybrid_naive_bayes.py   # Pipeline KDD + Hybrid Naive Bayes Classifier
│   │   ├── train_kdd_pipeline.py   # Skrip pelatihan KDD & Confusion Matrix 4x4
│   │   └── predictor.py            # Layanan validasi berkas & inferensi batch
│   ├── tests/
│   │   └── test_blackbox_api.py    # Pengujian otomatis Black-Box Testing (BAB II 2.10)
│   ├── app.py                      # Aplikasi utama REST API Flask
│   ├── auth.py                     # Bcrypt password hashing & JWT Bearer Auth
│   ├── config.py                   # Konfigurasi TiDB Cloud MySQL / MySQL / SQLite
│   ├── exporter.py                 # Generator laporan .xlsx, .csv, dan template Excel
│   ├── models.py                   # Model SQLAlchemy ORM (4 tabel ERD)
│   ├── requirements.txt            # Dependensi Python Backend
│   └── .env.example                # Contoh variabel lingkungan backend
├── database/
│   └── schema.sql                  # DDL MySQL 8.0 / TiDB Cloud Serverless
├── dataset/
│   ├── Konsultasi Karir.xlsx       # Dataset latih historis PT Vinix Seven Aurum (2.975 baris)
│   ├── Sampel_Unggahan_Admin_VINIX7.xlsx   # Berkas sampel uji unggahan Admin (35 kandidat)
│   └── Template_Unggahan_Kandidat_VINIX7.xlsx # Template resmi unggahan Excel
├── frontend/
│   ├── src/                        # Kode sumber ReactJS + Tailwind CSS
│   ├── vercel.json                 # Konfigurasi deploy SPA di Vercel
│   └── package.json                # Dependensi Frontend Vite
└── render.yaml                     # Blueprint deploy Backend Flask di Render
```

---

## 3. Cara Menjalankan di Komputer Lokal

### A. Persiapan & Menjalankan Backend (Flask API)
Dari direktori *root* proyek:

```powershell
# 1. Instal dependensi Python (jika belum terpasang)
pip install -r backend/requirements.txt

# 2. (Opsional) Latih ulang pipeline KDD & ekspor model .joblib
python -m backend.ml.train_kdd_pipeline

# 3. Jalankan server REST API Flask di port 5000
python -m backend.app
```
> **Catatan Basis Data**: Tanpa konfigurasi `.env`, sistem secara otomatis menggunakan basis data lokal SQLite (`backend/instance/vinix7_karir.db`) dan membuat akun Admin bawaan sehingga dapat langsung dijalankan. Untuk menghubungkan ke **MySQL lokal** atau **TiDB Cloud Serverless**, salin `backend/.env.example` menjadi `backend/.env` lalu isi `DATABASE_URL`.

### B. Menjalankan Frontend (ReactJS + Vite + Tailwind CSS)
Buka terminal kedua dari direktori *root* proyek:

```powershell
cd frontend
npm install
npm run dev
```
Buka peramban pada alamat `http://localhost:5173`.

### C. Akun Administrator Bawaan
- **Email**: `admin@vinix7.id`
- **Kata Sandi**: `AdminVinix7!`

---

## 4. Panduan Cloud Deployment (Vercel + Render + TiDB Cloud)

1. **Basis Data Cloud (`TiDB Cloud Serverless`)**:
   - Buat cluster gratis MySQL-compatible di TiDB Cloud, jalankan skrip `database/schema.sql` (atau biarkan SQLAlchemy menginisialisasi tabel saat startup), lalu salin URI koneksi port `4000`:
     `mysql+pymysql://<USER>:<PASSWORD>@<HOST>.tidbcloud.com:4000/vinix7_karir_db`
2. **Backend API (`Render`)**:
   - Hubungkan repositori GitHub ke Render menggunakan `render.yaml`.
   - Isi variabel lingkungan `DATABASE_URL` dengan URI TiDB Cloud dan `DB_USE_SSL=true`.
3. **Frontend Web Admin (`Vercel`)**:
   - Impor proyek ke Vercel dengan **Root Directory** diatur ke `frontend`.
   - Tambahkan variabel lingkungan `VITE_API_BASE_URL=https://<nama-layanan-anda>.onrender.com`, lalu klik **Deploy**.
