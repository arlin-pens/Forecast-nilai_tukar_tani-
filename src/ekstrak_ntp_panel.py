"""
Ekstrak tabel NTP BPS (2018=100) -> data panel (provinsi x periode).

Jalankan:
    python ekstrak_ntp_panel.py                       # pakai nama file default
    python ekstrak_ntp_panel.py input.xlsx output.xlsx

Kebutuhan: pip install pandas openpyxl
"""
import sys
import numpy as np
import pandas as pd
from openpyxl import load_workbook

# ---------------------------------------------------------------- pengaturan
FILE_IN = sys.argv[1] if len(sys.argv) > 1 else "NTP menurut provinsi.xlsx"
FILE_OUT = sys.argv[2] if len(sys.argv) > 2 else "ntp_panel.xlsx"
START = "2020-01-01"  # ganti "2019-01-01" jika ingin menyertakan 2019

# posisi baris pada file BPS (indeks mulai 0)
BARIS_KATEGORI, BARIS_TAHUN, BARIS_BULAN, BARIS_DATA_AWAL = 1, 2, 3, 4
KOLOM_AKHIR_TABEL = "INDONESIA"  # baris terakhir tabel; teks di bawahnya dibuang

BULAN = {
    "Januari": 1, "Februari": 2, "Maret": 3, "April": 4, "Mei": 5, "Juni": 6,
    "Juli": 7, "Agustus": 8, "September": 9, "Oktober": 10,
    "November": 11, "Desember": 12,
}  # kolom "Tahunan" otomatis terlewati karena tidak ada di sini

# nama kategori di file -> nama kolom pendek (urutan = urutan kolom output)
KATEGORI = {
    "Petani": "petani",
    "Petani Tanaman Pangan": "tanaman_pangan",
    "Petani Hortikultura": "hortikultura",
    "Petani Tanaman Perkebunan": "perkebunan",
    "Petani Peternakan": "peternakan",
    "Nelayan": "nelayan",
    "Pembudidayaan Ikan": "pembudidaya_ikan",
    "Nelayan dan Pembudidayaan Ikan": "perikanan_gabungan",
}


def ke_angka(v):
    """'-', kosong, atau teks non-angka -> NaN; koma desimal -> titik."""
    if v is None:
        return np.nan
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(",", ".")
    if s in ("", "-"):
        return np.nan
    try:
        return float(s)
    except ValueError:
        return np.nan


def ekstrak_panel(path_in, start):
    ws = load_workbook(path_in, data_only=True).worksheets[0]
    rows = list(ws.iter_rows(values_only=True))

    # 1) peta kolom -> (kategori, tahun, bulan); sel gabungan diisi ke kanan
    kat = thn = None
    meta = []
    for j in range(1, len(rows[BARIS_BULAN])):
        if rows[BARIS_KATEGORI][j] is not None:
            kat = str(rows[BARIS_KATEGORI][j]).strip()
        if rows[BARIS_TAHUN][j] is not None:
            thn = int(float(rows[BARIS_TAHUN][j]))
        bln = rows[BARIS_BULAN][j]
        bln = str(bln).strip() if bln is not None else None
        if bln in BULAN:
            meta.append((j, kat, thn, BULAN[bln]))

    ditemukan = {m[1] for m in meta}
    hilang = set(KATEGORI) - ditemukan
    if hilang:
        raise ValueError(f"Kategori tidak ditemukan di file: {hilang}. "
                         f"Yang ada: {ditemukan}")

    # 2) ambil baris data sampai 'INDONESIA' (teks di bawahnya dibuang)
    catatan, urutan_prov = [], []
    for r in rows[BARIS_DATA_AWAL:]:
        nama = r[0]
        if nama is None or str(nama).strip() == "":
            continue
        nama = str(nama).strip()
        urutan_prov.append(nama)
        catatan.append(r)
        if nama.upper() == KOLOM_AKHIR_TABEL:
            break
    else:
        raise ValueError("Baris 'INDONESIA' tidak ditemukan; cek posisi tabel.")

    # 3) bentuk long -> pivot menjadi satu kolom per kategori
    rec = []
    for r in catatan:
        prov = str(r[0]).strip()
        for j, k, t, b in meta:
            if k in KATEGORI:
                rec.append((prov, KATEGORI[k], pd.Timestamp(t, b, 1), ke_angka(r[j])))
    long = pd.DataFrame(rec, columns=["provinsi", "kategori", "periode", "ntp"])
    panel = (long.pivot_table(index=["provinsi", "periode"], columns="kategori",
                              values="ntp", aggfunc="first")
                 .reindex(columns=list(KATEGORI.values()))
                 .reset_index())

    # 4) batas periode, buang baris yang seluruh kategorinya kosong
    panel = panel[panel["periode"] >= pd.Timestamp(start)]
    panel = panel.dropna(how="all", subset=list(KATEGORI.values()))

    # 5) urutkan: sesuai urutan provinsi di file, lalu waktu
    panel["provinsi"] = pd.Categorical(panel["provinsi"], categories=urutan_prov,
                                       ordered=True)
    panel = panel.sort_values(["provinsi", "periode"]).reset_index(drop=True)
    panel["provinsi"] = panel["provinsi"].astype(str)
    return panel


def validasi(panel):
    print("Bentuk data :", panel.shape)
    print("Wilayah     :", panel["provinsi"].nunique(), "(termasuk baris INDONESIA)")
    print("Periode     :", panel["periode"].min().strftime("%Y-%m"), "s.d.",
          panel["periode"].max().strftime("%Y-%m"))
    print("\nNilai kosong per kolom:\n", panel.isna().sum().to_string())

    # cek silang dengan rilis BPS (hanya jika periodenya ada di data)
    acuan = [("INDONESIA", "2026-10-01", "petani", 132.60),
             ("JAWA TIMUR", "2026-11-01", "petani", 122.92),
             ("NUSA TENGGARA TIMUR", "2026-11-01", "petani", 102.42),
             ("NUSA TENGGARA TIMUR", "2026-11-01", "hortikultura", 95.63)]
    print("\nCek silang dengan rilis BPS:")
    for prov, per, kol, nilai in acuan:
        s = panel[(panel.provinsi == prov) & (panel.periode == per)][kol]
        ok = (not s.empty) and np.isclose(s.iloc[0], nilai)
        print(f"  {prov:22s} {per[:7]} {kol:14s} file={s.iloc[0] if not s.empty else None}"
              f"  BPS={nilai}  {'OK' if ok else 'BEDA'}")


if __name__ == "__main__":
    panel = ekstrak_panel(FILE_IN, START)
    validasi(panel)
    with pd.ExcelWriter(FILE_OUT, engine="openpyxl", datetime_format="yyyy-mm") as w:
        panel.to_excel(w, index=False, sheet_name="panel_ntp")
    # panel.to_csv("ntp_panel.csv", index=False)  # aktifkan jika butuh CSV juga
    print(f"\nTersimpan: {FILE_OUT}")
