"""Pembacaan data dan perhitungan turunan untuk dashboard NTP.

Semua jalur file dihitung dari lokasi file ini, sehingga aman dijalankan dari folder mana pun.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
FILE_PANEL = ROOT / "data" / "processed" / "ntp_panel.xlsx"
FILE_EVAL = ROOT / "output" / "hasil_evaluasi.csv"
FILE_FORECAST = ROOT / "output" / "forecast.csv"

NASIONAL = "INDONESIA"
KOLOM_NTP = [
    "petani", "tanaman_pangan", "hortikultura", "perkebunan",
    "peternakan", "nelayan", "pembudidaya_ikan", "perikanan_gabungan",
]
LABEL = {
    "petani": "Petani (gabungan)",
    "tanaman_pangan": "Tanaman Pangan",
    "hortikultura": "Hortikultura",
    "perkebunan": "Perkebunan",
    "peternakan": "Peternakan",
    "nelayan": "Nelayan",
    "pembudidaya_ikan": "Pembudidaya Ikan",
    "perikanan_gabungan": "Perikanan (gabungan)",
}

# Palet warna konsisten berbasis Modern Editorial Palette
WARNA = {
    "petani": "#343D3A",              # Deep Charcoal Text
    "tanaman_pangan": "#648A76",      # Primary Sage
    "hortikultura": "#C98272",        # Terracotta
    "perkebunan": "#8AA6BD",          # Muted Blue
    "peternakan": "#D8BE94",          # Warm Sand
    "nelayan": "#76A59D",             # Soft Teal Sage
    "pembudidaya_ikan": "#A99BC5",    # Lavender
    "perikanan_gabungan": "#B2967D",  # Warm Taupe
}

BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]

# Titik ibu kota provinsi (perkiraan lintang, bujur) untuk peta gelembung.
KOORDINAT = {
    "ACEH": (5.55, 95.32), "SUMATERA UTARA": (3.59, 98.67), "SUMATERA BARAT": (-0.95, 100.35),
    "RIAU": (0.51, 101.45), "JAMBI": (-1.61, 103.61), "SUMATERA SELATAN": (-2.98, 104.75),
    "BENGKULU": (-3.80, 102.26), "LAMPUNG": (-5.43, 105.26),
    "KEP. BANGKA BELITUNG": (-2.13, 106.11), "KEP. RIAU": (0.92, 104.45),
    "DKI JAKARTA": (-6.21, 106.85), "JAWA BARAT": (-6.91, 107.61),
    "JAWA TENGAH": (-6.97, 110.42), "DI YOGYAKARTA": (-7.80, 110.36),
    "JAWA TIMUR": (-7.25, 112.75), "BANTEN": (-6.12, 106.15), "BALI": (-8.65, 115.22),
    "NUSA TENGGARA BARAT": (-8.58, 116.12), "NUSA TENGGARA TIMUR": (-10.18, 123.60),
    "KALIMANTAN BARAT": (-0.03, 109.33), "KALIMANTAN TENGAH": (-2.21, 113.92),
    "KALIMANTAN SELATAN": (-3.44, 114.83), "KALIMANTAN TIMUR": (-0.50, 117.15),
    "KALIMANTAN UTARA": (2.84, 117.37), "SULAWESI UTARA": (1.47, 124.84),
    "SULAWESI TENGAH": (-0.90, 119.87), "SULAWESI SELATAN": (-5.15, 119.43),
    "SULAWESI TENGGARA": (-3.97, 122.51), "GORONTALO": (0.54, 123.06),
    "SULAWESI BARAT": (-2.68, 118.89), "MALUKU": (-3.70, 128.18),
    "MALUKU UTARA": (0.74, 127.57), "PAPUA BARAT": (-0.86, 134.06),
    "PAPUA BARAT DAYA": (-0.88, 131.26), "PAPUA": (-2.53, 140.72),
    "PAPUA TENGAH": (-3.37, 135.48), "PAPUA PEGUNUNGAN": (-4.09, 138.95),
    "PAPUA SELATAN": (-8.50, 140.40),
}


def nama_tampil(p):
    """KEP. BANGKA BELITUNG -> Kep. Bangka Belitung; DKI/DI dikembalikan huruf besar."""
    if p in (NASIONAL, "Indonesia (nasional)"):
        return "Indonesia (nasional)"
    return p.title().replace("Dki ", "DKI ").replace("Di ", "DI ")


def label_periode(ts):
    ts = pd.Timestamp(ts)
    return f"{BULAN[ts.month - 1]} {ts.year}"


@st.cache_data(show_spinner=False)
def muat_panel():
    df = pd.read_excel(FILE_PANEL)
    df["periode"] = pd.to_datetime(df["periode"])
    return df.sort_values(["provinsi", "periode"]).reset_index(drop=True)


@st.cache_data(show_spinner=False)
def muat_evaluasi():
    if not FILE_EVAL.exists():
        return pd.DataFrame()
    df = pd.read_csv(FILE_EVAL)
    return df


@st.cache_data(show_spinner=False)
def muat_forecast():
    if not FILE_FORECAST.exists():
        return pd.DataFrame()
    df = pd.read_csv(FILE_FORECAST)
    df["periode"] = pd.to_datetime(df["periode"])
    return df.sort_values(["provinsi", "kategori", "model", "periode"]).reset_index(drop=True)


def wilayah_tersedia(df, kolom):
    """Wilayah yang punya minimal satu nilai pada kategori terpilih."""
    ada = df.groupby("provinsi")[kolom].count()
    return list(ada[ada > 0].index)


def tabel_periode(df, kolom, periode):
    """Nilai per provinsi (tanpa agregat nasional) pada satu bulan, tanpa nilai kosong."""
    t = df[(df["periode"] == periode) & (df["provinsi"] != NASIONAL)][["provinsi", kolom]]
    t = t.dropna().rename(columns={kolom: "nilai"})
    t["nama"] = t["provinsi"].map(nama_tampil)
    return t.reset_index(drop=True)


def nilai_wilayah(df, wilayah, kolom, periode):
    s = df[(df["provinsi"] == wilayah) & (df["periode"] == periode)][kolom]
    return float(s.iloc[0]) if len(s) and pd.notna(s.iloc[0]) else np.nan


def pertumbuhan(df, kolom):
    """Tabel panjang: provinsi, periode, nilai, m_to_m (%), y_on_y (%)."""
    d = df[["provinsi", "periode", kolom]].dropna().rename(columns={kolom: "nilai"}).copy()
    g = d.groupby("provinsi")["nilai"]
    d["m_to_m"] = g.pct_change(1) * 100
    d["y_on_y"] = g.pct_change(12) * 100
    return d


def ke_panjang(df, kolom_list=None):
    kolom_list = kolom_list or KOLOM_NTP
    return df.melt(
        id_vars=["provinsi", "periode"],
        value_vars=kolom_list,
        var_name="kategori",
        value_name="ntp",
    ).dropna()


def perubahan_bulanan(df):
    """Perubahan persen bulanan per provinsi untuk semua kategori."""
    d = df.sort_values(["provinsi", "periode"]).copy()
    d[KOLOM_NTP] = d.groupby("provinsi")[KOLOM_NTP].pct_change() * 100
    return d