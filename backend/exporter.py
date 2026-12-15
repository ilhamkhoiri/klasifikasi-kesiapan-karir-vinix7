"""
Utilitas Pembuatan Laporan Ekspor Hasil Klasifikasi (.xlsx & .csv)
serta Berkas Template Resmi Unggahan Kandidat PT Vinix Seven Aurum (VINIX7).
"""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import io
from typing import Any, Dict, List, Optional
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from backend.ml.schema_mapper import CLASS_LABELS
from backend.models import KandidatAsesmen

EXPORT_HEADERS: List[str] = [
    "No",
    "ID Asesmen",
    "ID Batch",
    "Berkas Batch",
    "Nama Kandidat",
    "Email Kandidat",
    "Asal Instansi / Kampus",
    "Jurusan / Prodi",
    "IPK",
    "Skor M1 (Background)",
    "Skor M2 (Skills)",
    "Skor M3 (Industry)",
    "Skor M4 (Interest)",
    "Skor M5 (Compass)",
    "Skor M6 (Company)",
    "Skor M7 (Branding)",
    "Skor M8 (Ambisi)",
    "Skor M9 (Resiliensi)",
    "Work Values",
    "Work Style",
    "Cognitive Style",
    "Verdict Kesiapan",
    "Prob. Sangat Siap",
    "Prob. Siap Masuk Industri",
    "Prob. Hampir Siap",
    "Prob. Perlu Persiapan",
    "Waktu Klasifikasi (UTC)",
]


def _record_to_export_row(idx: int, item: KandidatAsesmen) -> List[Any]:
    h = item.hasil
    b = item.batch
    return [
        idx,
        item.id_asesmen,
        item.id_batch,
        b.nama_file if b else "-",
        item.nama_kandidat,
        item.email_kandidat or "-",
        item.asal_instansi or "-",
        item.jurusan or "-",
        round(float(item.ipk), 2) if item.ipk is not None else None,
        round(float(item.skor_m1), 2),
        round(float(item.skor_m2), 2),
        round(float(item.skor_m3), 2),
        round(float(item.skor_m4), 2),
        round(float(item.skor_m5), 2),
        round(float(item.skor_m6), 2),
        round(float(item.skor_m7), 2),
        round(float(item.skor_m8), 2),
        round(float(item.skor_m9), 2),
        item.work_values or "-",
        item.work_style or "-",
        item.cognitive_style or "-",
        h.verdict_kesiapan if h else "-",
        round(float(h.prob_sangat_siap), 4) if h else 0.0,
        round(float(h.prob_siap_industri), 4) if h else 0.0,
        round(float(h.prob_hampir_siap), 4) if h else 0.0,
        round(float(h.prob_perlu_persiapan), 4) if h else 0.0,
        h.classified_at.strftime("%Y-%m-%d %H:%M:%S") if (h and h.classified_at) else "-",
    ]


def build_csv_bytes(records: List[KandidatAsesmen]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(EXPORT_HEADERS)
    for idx, rec in enumerate(records, start=1):
        writer.writerow(_record_to_export_row(idx, rec))
    # Tambahkan UTF-8 BOM agar Microsoft Excel di Windows membaca karakter dengan rapi
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def build_xlsx_bytes(records: List[KandidatAsesmen], filter_summary: Optional[str] = None) -> bytes:
    wb = Workbook()

    # Sheet 1: Data Hasil Klasifikasi
    ws = wb.active
    ws.title = "Hasil Klasifikasi"

    navy_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    gold_fill = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    title_font = Font(name="Calibri", size=13, bold=True, color="0F172A")
    bold_cell_font = Font(name="Calibri", size=10, bold=True)
    thin_side = Side(border_style="thin", color="CBD5E1")
    cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    verdict_fills: Dict[str, PatternFill] = {
        "Sangat Siap": PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid"),
        "Siap Masuk Industri": PatternFill(start_color="DBEAFE", end_color="DBEAFE", fill_type="solid"),
        "Hampir Siap": PatternFill(start_color="FEF9C3", end_color="FEF9C3", fill_type="solid"),
        "Perlu Persiapan": PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid"),
    }

    ws["A1"] = "LAPORAN HASIL KLASIFIKASI TINGKAT KESIAPAN KARIR - PT VINIX SEVEN AURUM (VINIX7)"
    ws["A1"].font = title_font
    ws["A2"] = (
        f"Diekspor pada: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')} | "
        f"Total Kandidat: {len(records)} | Filter: {filter_summary or 'Semua Data'}"
    )
    ws["A2"].font = Font(name="Calibri", size=10, italic=True, color="475569")

    header_row_idx = 4
    for col_idx, col_title in enumerate(EXPORT_HEADERS, start=1):
        cell = ws.cell(row=header_row_idx, column=col_idx, value=col_title)
        cell.fill = navy_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = cell_border
    ws.row_dimensions[header_row_idx].height = 28

    counts = {lbl: 0 for lbl in CLASS_LABELS}
    for row_offset, rec in enumerate(records, start=1):
        excel_row = header_row_idx + row_offset
        vals = _record_to_export_row(row_offset, rec)
        verdict_val = vals[21]
        if verdict_val in counts:
            counts[verdict_val] += 1

        for col_idx, val in enumerate(vals, start=1):
            c = ws.cell(row=excel_row, column=col_idx, value=val)
            c.border = cell_border
            if col_idx == 22 and verdict_val in verdict_fills:
                c.fill = verdict_fills[verdict_val]
                c.font = bold_cell_font
            if col_idx in {23, 24, 25, 26}:
                c.number_format = "0.00%"

    ws.freeze_panes = "F5"

    # Lebar kolom proporsional
    for col_idx, col_title in enumerate(EXPORT_HEADERS, start=1):
        col_letter = get_column_letter(col_idx)
        base_w = max(len(col_title) + 4, 13)
        if col_title in {"Nama Kandidat", "Asal Instansi / Kampus", "Work Values", "Berkas Batch"}:
            base_w = 26
        elif col_title in {"No", "ID Asesmen", "ID Batch", "IPK"}:
            base_w = 11
        ws.column_dimensions[col_letter].width = base_w

    # Sheet 2: Ringkasan Distribusi Kesiapan
    ws_sum = wb.create_sheet(title="Ringkasan Statistik")
    ws_sum["A1"] = "Ringkasan Distribusi Tingkat Kesiapan Karir (Naive Bayes)"
    ws_sum["A1"].font = title_font

    sum_headers = ["Kategori Verdict Kesiapan", "Jumlah Kandidat", "Persentase"]
    for c_idx, title in enumerate(sum_headers, start=1):
        c = ws_sum.cell(row=3, column=c_idx, value=title)
        c.fill = navy_fill
        c.font = header_font
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = cell_border

    total_n = max(len(records), 1)
    for idx, lbl in enumerate(CLASS_LABELS, start=4):
        cnt = counts[lbl]
        pct = cnt / total_n if records else 0.0
        c1 = ws_sum.cell(row=idx, column=1, value=lbl)
        c2 = ws_sum.cell(row=idx, column=2, value=cnt)
        c3 = ws_sum.cell(row=idx, column=3, value=pct)
        c3.number_format = "0.00%"
        for c in (c1, c2, c3):
            c.border = cell_border
            if lbl in verdict_fills:
                c.fill = verdict_fills[lbl]

    total_row = 4 + len(CLASS_LABELS)
    ws_sum.cell(row=total_row, column=1, value="TOTAL KANDIDAT").font = Font(bold=True)
    ws_sum.cell(row=total_row, column=2, value=len(records)).font = Font(bold=True)
    c_tot_pct = ws_sum.cell(row=total_row, column=3, value=1.0 if records else 0.0)
    c_tot_pct.number_format = "0.00%"
    c_tot_pct.font = Font(bold=True)
    for c_idx in range(1, 4):
        cell = ws_sum.cell(row=total_row, column=c_idx)
        cell.fill = gold_fill
        cell.border = cell_border

    ws_sum.column_dimensions["A"].width = 28
    ws_sum.column_dimensions["B"].width = 20
    ws_sum.column_dimensions["C"].width = 18

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def build_template_xlsx_bytes() -> bytes:
    """Membuat berkas template Excel standar apabila berkas statis tidak ditemukan."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Template Kandidat VINIX7"

    headers = [
        "Nama Lengkap",
        "Email Kandidat",
        "Perguruan Tinggi",
        "Program Studi",
        "IPK",
        "Skor M1 (Background)",
        "Skor M2 (Skills)",
        "Skor M3 (Industry)",
        "Skor M4 (Interest)",
        "Skor M5 (Compass)",
        "Skor M6 (Company)",
        "Skor M7 (Branding)",
        "Skor M8 (Ambisi)",
        "Skor M9 (Resiliensi)",
        "Work Values",
        "Work Style",
        "Cognitive Style",
    ]
    ws.append(headers)
    ws.append(
        [
            "Raka Pratama",
            "raka.pratama@kampus.ac.id",
            "Universitas Gadjah Mada",
            "Ilmu Komputer",
            3.85,
            9,
            13,
            9,
            15,
            10,
            10,
            8,
            9,
            9,
            "growth, learning, impact",
            "flex",
            "analytical",
        ]
    )
    ws.append(
        [
            "Nadia Maharani",
            "nadia.m@kampus.ac.id",
            "Universitas Brawijaya",
            "Manajemen",
            3.52,
            7,
            9,
            7,
            12,
            8,
            9,
            6,
            8,
            6,
            "salary, stability, wlb",
            "big",
            "social",
        ]
    )

    navy_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    for idx, h in enumerate(headers, start=1):
        c = ws.cell(row=1, column=idx)
        c.fill = navy_fill
        c.font = header_font
        ws.column_dimensions[get_column_letter(idx)].width = max(len(h) + 4, 15)

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
