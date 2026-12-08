"""Komponen UI dan pemuat stylesheet untuk Modern Editorial Analytics Dashboard."""
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
FILE_CSS = ROOT / "assets" / "css" / "style.css"

FALLBACK_CSS = """
.block-container {padding-top: 1.6rem; padding-bottom: 2rem; max-width: 1440px;}
.judul {font-size: 1.65rem; font-weight: 700; color: #343D3A; margin: 0 0 .2rem 0;}
.subjudul {color: #5E6B66; font-size: .92rem; margin-bottom: 1rem;}
.kpi {background: #FFFFFF; border: 1px solid #E5E0D5; border-radius: 14px;
      padding: 15px 18px; box-shadow: 0 2px 8px rgba(52, 61, 58, .04); height: 100%;
      border-top: 4px solid var(--aksen, #648A76);}
.kpi-label {color: #67746F; font-size: .75rem; font-weight: 700; text-transform: uppercase;}
.kpi-value {color: #343D3A; font-size: 1.45rem; font-weight: 700; margin-top: 2px;}
.kpi-sub {font-size: .80rem; margin-top: 4px; color: #67746F;}
.kpi-naik {color: #48735D; font-weight: 600;}
.kpi-turun {color: #B56250; font-weight: 600;}
.catatan {background: #FFFFFF; border: 1px solid #E5E0D5; border-left: 4px solid #8AA6BD;
          border-radius: 12px; padding: 12px 16px; color: #46524E; font-size: .88rem;}
"""


def terapkan_css():
    if FILE_CSS.exists():
        css_text = FILE_CSS.read_text(encoding="utf-8")
        st.markdown(f"<style>{css_text}</style>", unsafe_allow_html=True)
    else:
        st.markdown(f"<style>{FALLBACK_CSS}</style>", unsafe_allow_html=True)


def header_editorial(teks, sub="", kicker="ANALITIK NILAI TUKAR PETANI • INDONESIA"):
    st.markdown(
        f'<div class="editorial-header">'
        f'<div class="editorial-kicker">{kicker}</div>'
        f'<div class="judul">{teks}</div>'
        f'<div class="subjudul">{sub}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def bagian_judul(teks, deskripsi=""):
    desc_html = f'<div class="sec-desc">{deskripsi}</div>' if deskripsi else ""
    st.markdown(f'<div class="sec-title">{teks}</div>{desc_html}', unsafe_allow_html=True)


def kartu_kpi(label, nilai, sub="", arah=None, aksen="#648A76"):
    """arah: 'naik' / 'turun' / None; menampilkan indikator panah lembut."""
    panah = {"naik": "&#9650; ", "turun": "&#9660; "}.get(arah, "")
    kelas = {"naik": "kpi-naik", "turun": "kpi-turun"}.get(arah, "")
    st.markdown(
        f'<div class="kpi" style="--aksen:{aksen}">'
        f'<div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{nilai}</div>'
        f'<div class="kpi-sub"><span class="{kelas}">{panah}{sub}</span></div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def catatan(teks):
    st.markdown(f'<div class="catatan">{teks}</div>', unsafe_allow_html=True)


def badge_sumber(teks):
    st.markdown(f'<span class="badge-info">{teks}</span>', unsafe_allow_html=True)