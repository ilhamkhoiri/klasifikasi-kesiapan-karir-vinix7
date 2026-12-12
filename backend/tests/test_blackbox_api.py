"""
Suite Pengujian Otomatis Black-Box Testing (Sesuai BAB II Subbab 2.10 Black-Box Testing).
Memverifikasi seluruh skenario fungsional Use Case Diagram, ERD, dan cabang keputusan Flowchart Sistem.
"""

from __future__ import annotations

import io
from pathlib import Path
import unittest
from openpyxl import Workbook, load_workbook
import pandas as pd

from backend.app import create_app
from backend.config import ROOT_DIR


class Vinix7BlackBoxAPITestSuite(unittest.TestCase):
    def setUp(self) -> None:
        self.app = create_app(
            {
                "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
                "TESTING": True,
            }
        )
        self.client = self.app.test_client()

    def _get_auth_headers(self) -> dict[str, str]:
        res = self.client.post(
            "/api/auth/login",
            json={"email": "admin@vinix7.id", "password": "AdminVinix7!"},
        )
        self.assertEqual(res.status_code, 200)
        token = res.get_json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    def test_01_health_and_model_loaded(self) -> None:
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertTrue(body["success"])
        self.assertTrue(body["model_loaded"])
        self.assertGreaterEqual(body["model_accuracy"], 0.90)

    def test_02_login_invalid_and_valid_and_auth_guard(self) -> None:
        # 1. Akses tanpa token harus ditolak (401)
        unauth = self.client.get("/api/dashboard/stats")
        self.assertEqual(unauth.status_code, 401)

        # 2. Login dengan password salah harus mengembalikan Pesan Kesalahan Login (401)
        bad_login = self.client.post(
            "/api/auth/login",
            json={"email": "admin@vinix7.id", "password": "PasswordSalah123"},
        )
        self.assertEqual(bad_login.status_code, 401)
        self.assertEqual(bad_login.get_json()["error_type"], "LOGIN_ERROR")

        # 3. Login valid berhasil & endpoint /me serta /logout merespons 200
        headers = self._get_auth_headers()
        me_res = self.client.get("/api/auth/me", headers=headers)
        self.assertEqual(me_res.status_code, 200)
        self.assertEqual(me_res.get_json()["admin"]["email"], "admin@vinix7.id")

        logout_res = self.client.post("/api/auth/logout", headers=headers)
        self.assertEqual(logout_res.status_code, 200)

    def test_03_upload_rejects_invalid_extension_and_empty_file(self) -> None:
        headers = self._get_auth_headers()

        # Ekstensi .txt harus ditolak (FORMAT_OR_SIZE_ERROR)
        res_txt = self.client.post(
            "/api/batches/upload",
            headers=headers,
            data={"file": (io.BytesIO(b"bukan berkas excel"), "data_salah.txt")},
            content_type="multipart/form-data",
        )
        self.assertEqual(res_txt.status_code, 400)
        self.assertEqual(res_txt.get_json()["error_type"], "FORMAT_OR_SIZE_ERROR")

        # Berkas 0 byte harus ditolak
        res_empty = self.client.post(
            "/api/batches/upload",
            headers=headers,
            data={"file": (io.BytesIO(b""), "kosong.xlsx")},
            content_type="multipart/form-data",
        )
        self.assertEqual(res_empty.status_code, 400)
        self.assertEqual(res_empty.get_json()["error_type"], "FORMAT_OR_SIZE_ERROR")

    def test_04_upload_rejects_missing_required_columns(self) -> None:
        headers = self._get_auth_headers()

        # Buat Excel tidak lengkap (hanya Nama Lengkap & Skor M1)
        wb = Workbook()
        ws = wb.active
        ws.append(["Nama Lengkap", "Skor M1 (Background)"])
        ws.append(["Budi Santoso", 8])
        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)

        res = self.client.post(
            "/api/batches/upload",
            headers=headers,
            data={"file": (buf, "kolom_kurang.xlsx")},
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 422)
        body = res.get_json()
        self.assertEqual(body["error_type"], "COLUMN_STRUCTURE_ERROR")
        self.assertIn("Skor M2 (Skills)", body["missing_columns"])
        self.assertIn("Work Style", body["missing_columns"])

    def test_05_full_e2e_upload_classify_filter_export_and_cascade_delete(self) -> None:
        headers = self._get_auth_headers()
        sample_path: Path = ROOT_DIR / "dataset" / "Sampel_Unggahan_Admin_VINIX7.xlsx"
        self.assertTrue(sample_path.exists())

        # 1. Unggah berkas Excel sampel 35 kandidat (termasuk sel kosong untuk uji imputasi)
        res_up = self.client.post(
            "/api/batches/upload",
            headers=headers,
            data={"file": (io.BytesIO(sample_path.read_bytes()), sample_path.name)},
            content_type="multipart/form-data",
        )
        self.assertEqual(res_up.status_code, 201)
        up_json = res_up.get_json()
        self.assertEqual(up_json["total_processed"], 35)
        batch_id = up_json["batch"]["id_batch"]

        # Pastikan total keempat kelas = 35
        self.assertEqual(sum(up_json["verdict_counts"].values()), 35)

        # 2. Cek Dashboard Statistik
        stats_res = self.client.get("/api/dashboard/stats", headers=headers)
        self.assertEqual(stats_res.status_code, 200)
        stats_json = stats_res.get_json()
        self.assertEqual(stats_json["summary"]["total_batches"], 1)
        self.assertEqual(stats_json["summary"]["total_kandidat"], 35)
        self.assertEqual(len(stats_json["metric_averages"]), 9)

        # 3. Filter & Pencarian Hasil Kandidat
        res_list = self.client.get(
            f"/api/results?batch_id={batch_id}&verdict=Sangat+Siap",
            headers=headers,
        )
        self.assertEqual(res_list.status_code, 200)
        sangat_siap_items = res_list.get_json()["items"]
        self.assertGreater(len(sangat_siap_items), 0)
        for item in sangat_siap_items:
            h = item["hasil_klasifikasi"]
            self.assertEqual(h["verdict_kesiapan"], "Sangat Siap")
            prob_sum = round(
                h["prob_sangat_siap"]
                + h["prob_siap_industri"]
                + h["prob_hampir_siap"]
                + h["prob_perlu_persiapan"],
                4,
            )
            self.assertAlmostEqual(prob_sum, 1.0, places=3)

        # 4. Detail Kandidat Tunggal
        first_id = sangat_siap_items[0]["id_asesmen"]
        res_det = self.client.get(f"/api/results/{first_id}", headers=headers)
        self.assertEqual(res_det.status_code, 200)
        self.assertEqual(res_det.get_json()["kandidat"]["id_asesmen"], first_id)

        # 5. Ekspor Laporan .XLSX dan .CSV serta Unduh Template
        exp_xlsx = self.client.get(
            f"/api/results/export?format=xlsx&batch_id={batch_id}",
            headers=headers,
        )
        self.assertEqual(exp_xlsx.status_code, 200)
        wb_exp = load_workbook(io.BytesIO(exp_xlsx.data))
        self.assertIn("Hasil Klasifikasi", wb_exp.sheetnames)
        self.assertIn("Ringkasan Statistik", wb_exp.sheetnames)

        exp_csv = self.client.get(
            f"/api/results/export?format=csv&batch_id={batch_id}",
            headers=headers,
        )
        self.assertEqual(exp_csv.status_code, 200)
        df_csv = pd.read_csv(io.BytesIO(exp_csv.data))
        self.assertEqual(len(df_csv), 35)

        tpl_res = self.client.get("/api/template/download")
        self.assertEqual(tpl_res.status_code, 200)

        # 6. Hapus Batch & Verifikasi Cascade Delete pada kandidat_asesmen & hasil_klasifikasi
        del_res = self.client.delete(f"/api/batches/{batch_id}", headers=headers)
        self.assertEqual(del_res.status_code, 200)

        stats_after = self.client.get("/api/dashboard/stats", headers=headers).get_json()
        self.assertEqual(stats_after["summary"]["total_batches"], 0)
        self.assertEqual(stats_after["summary"]["total_kandidat"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
