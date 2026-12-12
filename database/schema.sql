-- ============================================================================
-- SKEMA BASIS DATA RELASIONAL (TiDB Cloud Serverless MySQL / MySQL 8.0+)
-- Sistem Klasifikasi Tingkat Kesiapan Karir - Web Admin PT Vinix Seven Aurum
-- Sesuai Rancangan Entity Relationship Diagram (ERD) & BAB II Landasan Teori
-- ============================================================================

CREATE DATABASE IF NOT EXISTS db_vinix7_karir
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE db_vinix7_karir;

-- 1. Tabel Akun Administrator Web Admin VINIX7
CREATE TABLE IF NOT EXISTS admins (
    id_admin INT AUTO_INCREMENT PRIMARY KEY,
    nama_lengkap VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uk_admins_email UNIQUE (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Tabel Riwayat Unggahan Berkas Excel (Batch Upload)
CREATE TABLE IF NOT EXISTS upload_batches (
    id_batch INT AUTO_INCREMENT PRIMARY KEY,
    id_admin INT NOT NULL,
    nama_file VARCHAR(255) NOT NULL,
    total_baris INT NOT NULL DEFAULT 0,
    status_proses ENUM('pending', 'processing', 'completed', 'failed') NOT NULL DEFAULT 'processing',
    uploaded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_upload_batches_admin (id_admin),
    INDEX idx_upload_batches_uploaded_at (uploaded_at),
    CONSTRAINT fk_batches_admin
        FOREIGN KEY (id_admin) REFERENCES admins (id_admin)
        ON DELETE RESTRICT
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Tabel Metrik Asesmen & Profil Kandidat Pengguna Platform VINIX7
CREATE TABLE IF NOT EXISTS kandidat_asesmen (
    id_asesmen INT AUTO_INCREMENT PRIMARY KEY,
    id_batch INT NOT NULL,
    nama_kandidat VARCHAR(100) NOT NULL,
    email_kandidat VARCHAR(100) NULL,
    asal_instansi VARCHAR(150) NULL,
    jurusan VARCHAR(100) NULL,
    ipk DECIMAL(3,2) NULL,
    skor_m1 DECIMAL(5,2) NOT NULL COMMENT 'Skor M1 (Background)',
    skor_m2 DECIMAL(5,2) NOT NULL COMMENT 'Skor M2 (Skills)',
    skor_m3 DECIMAL(5,2) NOT NULL COMMENT 'Skor M3 (Industry)',
    skor_m4 DECIMAL(5,2) NOT NULL COMMENT 'Skor M4 (Interest)',
    skor_m5 DECIMAL(5,2) NOT NULL COMMENT 'Skor M5 (Compass)',
    skor_m6 DECIMAL(5,2) NOT NULL COMMENT 'Skor M6 (Company)',
    skor_m7 DECIMAL(5,2) NOT NULL COMMENT 'Skor M7 (Branding)',
    skor_m8 DECIMAL(5,2) NOT NULL COMMENT 'Skor M8 (Ambisi)',
    skor_m9 DECIMAL(5,2) NOT NULL COMMENT 'Skor M9 (Resiliensi)',
    work_values VARCHAR(100) NULL,
    work_style VARCHAR(100) NULL,
    cognitive_style VARCHAR(100) NULL,
    INDEX idx_kandidat_batch (id_batch),
    INDEX idx_kandidat_nama (nama_kandidat),
    CONSTRAINT fk_kandidat_batch
        FOREIGN KEY (id_batch) REFERENCES upload_batches (id_batch)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Tabel Hasil Klasifikasi Tingkat Kesiapan Karir (Naive Bayes)
CREATE TABLE IF NOT EXISTS hasil_klasifikasi (
    id_hasil INT AUTO_INCREMENT PRIMARY KEY,
    id_asesmen INT NOT NULL,
    verdict_kesiapan ENUM(
        'Sangat Siap',
        'Siap Masuk Industri',
        'Hampir Siap',
        'Perlu Persiapan'
    ) NOT NULL,
    prob_sangat_siap DECIMAL(5,4) NOT NULL,
    prob_siap_industri DECIMAL(5,4) NOT NULL,
    prob_hampir_siap DECIMAL(5,4) NOT NULL,
    prob_perlu_persiapan DECIMAL(5,4) NOT NULL,
    classified_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uk_hasil_asesmen UNIQUE (id_asesmen),
    INDEX idx_hasil_verdict (verdict_kesiapan),
    CONSTRAINT fk_hasil_asesmen
        FOREIGN KEY (id_asesmen) REFERENCES kandidat_asesmen (id_asesmen)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
