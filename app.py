"""Dashboard Analitik & Peramalan Nilai Tukar Petani (NTP) Indonesia.
Jalankan dari root proyek dengan perintah:
    streamlit run app.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import dash_charts as ch  # noqa: E402
import dash_data as dd  # noqa: E402
import dash_forecast as dfc  # noqa: E402
import dash_style as sty  # noqa: E402
import ntp_utils as nu  # noqa: E402

st.set_page_config(
    page_title="Dashboard Analitik NTP Indonesia",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded",
)
sty.terapkan_css()


@st.cache_data(show_spinner=False)
def hitung_perubahan(df):
    return dd.perubahan_bulanan(df)


@st.cache_data(show_spinner=False)
def hitung_pertumbuhan(df, kolom):
    return dd.pertumbuhan(df, kolom)


# Muat dataset utama
df = dd.muat_panel()
chg = hitung_perubahan(df)
ev_all = dd.muat_evaluasi()
semua_periode = sorted(df["periode"].unique(), reverse=True)

# =================================================================== SIDEBAR
with st.sidebar:
    st.markdown("### Navigasi & Filter Global")
    st.caption("Seluruh pengaturan di bawah ini menyelaraskan KPI, grafik analitik, dan proyeksi model.")

    kolom = st.selectbox(
        "1. Kategori pelaku usaha",
        dd.KOLOM_NTP,
        index=0,
        format_func=lambda k: dd.LABEL[k],
    )

    opsi_wilayah = dd.wilayah_tersedia(df, kolom)
    opsi_wilayah = [dd.NASIONAL] + sorted(p for p in opsi_wilayah if p != dd.NASIONAL)
    wilayah = st.selectbox(
        "2. Wilayah / Provinsi",
        opsi_wilayah,
        index=0,
        format_func=dd.nama_tampil,
        help="Daftar wilayah otomatis menyesuaikan ketersediaan data pada kategori terpilih.",
    )

    periode_raw = st.selectbox(
        "3. Bulan acuan",
        semua_periode,
        index=0,
        format_func=lambda t: dd.label_periode(pd.Timestamp(t)),
    )
    periode = pd.Timestamp(periode_raw)

    st.markdown("---")
    st.markdown("#### Parameter Peramalan")
    mode_model = st.radio(
        "4. Model forecasting",
        ["Bandingkan", "ARIMA", "SARIMA"],
        index=0,
        horizontal=True,
    )
    horizon = st.slider(
        "5. Horizon forecasting (bulan)",
        min_value=1,
        max_value=12,
        value=12,
        step=1,
    )

    st.markdown("#### Opsi Lapisan Grafik")
    show_ci = st.toggle("6. Confidence interval 95%", value=True)
    show_naive = st.toggle("7. Model pembanding Naive", value=True)
    show_fitted = st.toggle("8. Garis prediksi historis (fitted)", value=True)

    st.markdown("---")
    st.caption(
        "Sumber Data: Badan Pusat Statistik (BPS) • Indeks NTP (2018=100) • "
        f"Periode {dd.label_periode(df['periode'].min())} – {dd.label_periode(df['periode'].max())}."
    )

# ============================================================ EDITORIAL HEADER
sty.header_editorial(
    teks="Dashboard Nilai Tukar Petani (NTP) Indonesia",
    sub=(
        f"Kategori: <b>{dd.LABEL[kolom]}</b> &nbsp;|&nbsp; "
        f"Wilayah Fokus: <b>{dd.nama_tampil(wilayah)}</b> &nbsp;|&nbsp; "
        f"Bulan Acuan: <b>{dd.label_periode(periode)}</b> &nbsp;|&nbsp; "
        f"Mode Model: <b>{mode_model} ({horizon} bln)</b>"
    ),
)

# =================================================================== 5 KPI UTAMA
tbl = dd.tabel_periode(df, kolom, periode)
nilai_nas = dd.nilai_wilayah(df, dd.NASIONAL, kolom, periode)
periode_lalu = [t for t in sorted(df["periode"].unique()) if t < periode]
nilai_nas_lalu = (
    dd.nilai_wilayah(df, dd.NASIONAL, kolom, periode_lalu[-1]) if periode_lalu else np.nan
)

k1, k2, k3, k4, k5 = st.columns(5)
with k1:
    if pd.notna(nilai_nas):
        d = (nilai_nas / nilai_nas_lalu - 1) * 100 if pd.notna(nilai_nas_lalu) else np.nan
        sty.kartu_kpi(
            "NTP Nasional",
            f"{nilai_nas:.2f}",
            f"{d:+.2f}% (m-to-m)" if pd.notna(d) else "Periode awal seri",
            "naik" if pd.notna(d) and d > 0 else "turun" if pd.notna(d) and d < 0 else None,
            aksen="#343D3A",
        )
    else:
        sty.kartu_kpi("NTP Nasional", "n/a", "Data tidak tersedia", aksen="#343D3A")

with k2:
    sty.kartu_kpi(
        "Rata-rata Antarprovinsi",
        f"{tbl['nilai'].mean():.2f}" if len(tbl) else "n/a",
        f"Dari {len(tbl)} provinsi berdata",
        aksen="#8AA6BD",
    )

with k3:
    r_max = tbl.loc[tbl["nilai"].idxmax()] if len(tbl) else None
    sty.kartu_kpi(
        "Provinsi Tertinggi",
        r_max["nama"] if r_max is not None else "n/a",
        f"Indeks {r_max['nilai']:.2f}" if r_max is not None else "",
        "naik" if r_max is not None else None,
        aksen="#648A76",
    )

with k4:
    r_min = tbl.loc[tbl["nilai"].idxmin()] if len(tbl) else None
    sty.kartu_kpi(
        "Provinsi Terendah",
        r_min["nama"] if r_min is not None else "n/a",
        f"Indeks {r_min['nilai']:.2f}" if r_min is not None else "",
        "turun" if r_min is not None else None,
        aksen="#C98272",
    )

with k5:
    n100 = int((tbl["nilai"] >= 100).sum()) if len(tbl) else 0
    sty.kartu_kpi(
        "Provinsi NTP ≥ 100",
        f"{n100} Provinsi",
        f"{(n100 / len(tbl) * 100):.1f}% dari {len(tbl)} provinsi" if len(tbl) else "0 provinsi",
        aksen="#D8BE94",
    )

st.write("")

# ====================================================================== TABS
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
    [
        "Overview / Ringkasan",
        "Pertumbuhan NTP",
        "Dataset & EDA",
        "Model & Evaluasi",
        "Forecasting",
        "Kesimpulan",
    ]
)

# ---------------------------------------------------------------------- TAB 1
with tab1:
    if kolom == "petani":
        sty.catatan(
            "<b>Catatan Metodologis:</b> Kategori <b>Petani (gabungan)</b> merupakan indeks komposit dari "
            "subsektor yang tersedia di masing-masing provinsi (misalnya provinsi non-pesisir tidak memiliki "
            "subsektor nelayan). Untuk perbandingan lintas wilayah yang homogen, pilih subsektor spesifik."
        )
        st.write("")

    if tbl.empty:
        st.warning(f"Tidak terdapat data provinsi untuk kategori {dd.LABEL[kolom]} pada {dd.label_periode(periode)}.")
    else:
        c1, c2 = st.columns([3, 2])
        with c1:
            st.plotly_chart(
                ch.peta_gelembung(
                    tbl,
                    f"Sebaran Spasial NTP {dd.LABEL[kolom]} ({dd.label_periode(periode)})",
                ),
                width="stretch",
            )
            st.caption(
                "Catatan Peta: Visualisasi ini merupakan peta titik (bubble map) berbasis koordinat perkiraan "
                "ibu kota provinsi, bukan peta batas wilayah (choropleth). Warna hijau sage menandakan NTP ≥ 100 "
                "(surplus daya tukar) dan terracotta menandakan NTP < 100."
            )
        with c2:
            st.plotly_chart(
                ch.batang_peringkat(tbl, 10, True, "Top 10 Provinsi dengan NTP Tertinggi"),
                width="stretch",
            )

        c3, c4 = st.columns([3, 2])
        with c3:
            aktif = st.multiselect(
                "Pilih kategori untuk perbandingan tren historis nasional",
                dd.KOLOM_NTP,
                default=dd.KOLOM_NTP,
                format_func=lambda k: dd.LABEL[k],
            )
            st.plotly_chart(ch.tren_nasional(df, aktif or [kolom]), width="stretch")
        with c4:
            st.plotly_chart(
                ch.batang_peringkat(tbl, 10, False, "Bottom 10 Provinsi dengan NTP Terendah"),
                width="stretch",
            )

        sty.bagian_judul(
            "Perbandingan Seluruh Provinsi terhadap Skala Acuan 100",
            "Selisih positif menunjukkan indeks harga yang diterima petani (It) melampaui indeks harga yang dibayar petani (Ib).",
        )
        st.plotly_chart(
            ch.batang_jarak_100(
                tbl,
                f"Deviasi NTP dari Batas Impas 100 — {dd.LABEL[kolom]} ({dd.label_periode(periode)})",
            ),
            width="stretch",
        )

# ---------------------------------------------------------------------- TAB 2
with tab2:
    gp_all = hitung_pertumbuhan(df, kolom)
    gp = gp_all[gp_all["provinsi"] == wilayah].copy()
    gn = gp_all[gp_all["provinsi"] == dd.NASIONAL].copy()

    sty.catatan(
        "<b>Definisi Statistik:</b> Pertumbuhan <i>month-to-month</i> (<b>m-to-m</b>) mengukur persentase perubahan "
        "indeks NTP terhadap bulan sebelumnya, sedangkan <i>year-on-year</i> (<b>y-on-y</b>) membandingkan terhadap "
        "bulan yang sama pada tahun sebelumnya. Perubahan NTP mencerminkan dinamika daya tukar petani, bukan laju inflasi IHK."
    )
    st.write("")

    if gp["m_to_m"].notna().sum() == 0:
        st.warning("Jumlah observasi pada wilayah ini belum mencukupi untuk menghitung pertumbuhan bulanan.")
    else:
        g = gp.dropna(subset=["m_to_m"])
        naik = g.loc[g["m_to_m"].idxmax()]
        turun = g.loc[g["m_to_m"].idxmin()]
        yy = gp.dropna(subset=["y_on_y"])

        a, b, c, d_ = st.columns(4)
        with a:
            sty.kartu_kpi(
                "Rata-rata Pertumbuhan m-to-m",
                f"{g['m_to_m'].mean():+.2f}%",
                f"Wilayah: {dd.nama_tampil(wilayah)}",
                aksen="#8AA6BD",
            )
        with b:
            sty.kartu_kpi(
                "Kenaikan Bulanan Terbesar",
                f"{naik['m_to_m']:+.2f}%",
                f"Terjadi pada {dd.label_periode(naik['periode'])}",
                "naik",
                aksen="#648A76",
            )
        with c:
            sty.kartu_kpi(
                "Penurunan Bulanan Terdalam",
                f"{turun['m_to_m']:+.2f}%",
                f"Terjadi pada {dd.label_periode(turun['periode'])}",
                "turun",
                aksen="#C98272",
            )
        with d_:
            sty.kartu_kpi(
                "Pertumbuhan y-on-y Terakhir",
                f"{yy['y_on_y'].iloc[-1]:+.2f}%" if len(yy) else "n/a",
                dd.label_periode(yy["periode"].iloc[-1]) if len(yy) else "Belum tersedia 12 bulan",
                "naik" if len(yy) and yy["y_on_y"].iloc[-1] > 0 else "turun" if len(yy) and yy["y_on_y"].iloc[-1] < 0 else None,
                aksen="#D8BE94",
            )

        st.write("")
        st.plotly_chart(
            ch.garis_pertumbuhan(
                gp,
                gn,
                dd.nama_tampil(wilayah),
                None if wilayah == dd.NASIONAL else True,
            ),
            width="stretch",
        )

    n_bulan = st.slider(
        "Rentang bulan terakhir pada heatmap pertumbuhan tahunan (y-on-y)",
        min_value=6,
        max_value=36,
        value=12,
        step=1,
    )
    st.plotly_chart(
        ch.heatmap_yoy(gp_all[gp_all["provinsi"] != dd.NASIONAL], n_bulan),
        width="stretch",
    )

# ---------------------------------------------------------------------- TAB 3
with tab3:
    sty.bagian_judul(
        "Metadata Dataset & Cakupan Observasi",
        "Ringkasan struktur panel hasil ekstraksi data resmi Badan Pusat Statistik (BPS).",
    )
    m1, m2, m3 = st.columns(3)
    with m1:
        sty.kartu_kpi(
            "Total Observasi Panel",
            f"{len(df):,} baris",
            f"{df['provinsi'].nunique() - 1} provinsi + 1 agregat nasional",
            aksen="#648A76",
        )
    with m2:
        sty.kartu_kpi(
            "Cakupan Periode",
            f"{df['periode'].nunique()} Bulan",
            f"{dd.label_periode(df['periode'].min())} s.d. {dd.label_periode(df['periode'].max())}",
            aksen="#8AA6BD",
        )
    with m3:
        sty.kartu_kpi(
            "Variabel Indeks",
            "8 Kategori",
            "Tahun dasar 2018 = 100",
            aksen="#A99BC5",
        )

    st.write("")
    st.dataframe(
        pd.DataFrame(
            {
                "Kategori Pelaku Usaha": [dd.LABEL[k] for k in dd.KOLOM_NTP],
                "Kode Variabel": dd.KOLOM_NTP,
                "Observasi Terisi": [int(df[k].notna().sum()) for k in dd.KOLOM_NTP],
                "Observasi Kosong": [int(df[k].isna().sum()) for k in dd.KOLOM_NTP],
                "Kelengkapan (%)": [round(df[k].notna().mean() * 100, 1) for k in dd.KOLOM_NTP],
            }
        ),
        hide_index=True,
        width="stretch",
    )

    sty.bagian_judul("Eksplorasi Tabel Data Interaktif", "Filter berdasarkan wilayah dan rentang waktu, lalu unduh dalam format CSV.")
    f1, f2 = st.columns([2, 1])
    pilih_wil = f1.multiselect(
        "Filter wilayah",
        sorted(df["provinsi"].unique()),
        default=[wilayah],
        format_func=dd.nama_tampil,
    )
    rentang_tgl = f2.select_slider(
        "Rentang periode",
        options=sorted(df["periode"].unique()),
        value=(df["periode"].min(), df["periode"].max()),
        format_func=lambda t: dd.label_periode(pd.Timestamp(t)),
    )
    cuplik = df[
        df["provinsi"].isin(pilih_wil or [wilayah])
        & df["periode"].between(rentang_tgl[0], rentang_tgl[1])
    ]
    st.dataframe(cuplik, hide_index=True, width="stretch", height=260)
    st.download_button(
        "Unduh Dataset Terfilter (CSV)",
        cuplik.to_csv(index=False).encode("utf-8"),
        file_name="ntp_panel_terfilter.csv",
        mime="text/csv",
    )

    sty.bagian_judul("Ketersediaan Data & Distribusi Statistik", "Analisis sebaran nilai indeks NTP dan karakteristik statistik deskriptif.")
    st.plotly_chart(ch.heatmap_ketersediaan(df), width="stretch")

    e1, e2 = st.columns(2)
    e1.plotly_chart(ch.boxplot_kategori(df), width="stretch")
    e2.plotly_chart(ch.histogram_level(df, kolom), width="stretch")

    s = df[df["provinsi"] != dd.NASIONAL][kolom].dropna()
    if len(s):
        st.dataframe(
            pd.DataFrame(
                {
                    "Kategori": [dd.LABEL[kolom]],
                    "Observasi (n)": [len(s)],
                    "Mean": [s.mean()],
                    "Median": [s.median()],
                    "SD": [s.std()],
                    "CV (%)": [s.std() / s.mean() * 100],
                    "Min": [s.min()],
                    "Max": [s.max()],
                    "Skewness": [s.skew()],
                    "Kurtosis": [s.kurt()],
                }
            ).round(3),
            hide_index=True,
            width="stretch",
        )

    sty.bagian_judul("Analisis Volatilitas & Korelasi Antar Kategori")
    v1, v2 = st.columns(2)
    v1.plotly_chart(ch.histogram_perubahan(chg, kolom), width="stretch")
    v2.plotly_chart(ch.heatmap_volatilitas(chg), width="stretch")
    st.plotly_chart(ch.heatmap_korelasi(chg), width="stretch")

# ---------------------------------------------------------------------- TAB 4
with tab4:
    sty.bagian_judul(
        "Spesifikasi Model & Evaluasi Akurasi",
        f"Evaluasi dilakukan dengan skema Hold-Out (data latih s.d. {nu.CUTOFF}) dan Rolling-Origin Expanding Window.",
    )
    sty.badge_sumber("Metodologi Terverifikasi: Orde (p, d, q) dipilih melalui uji ADF+KPSS dan AIC minimum pada data latih")

    if ev_all.empty:
        st.warning("Berkas `output/hasil_evaluasi.csv` tidak ditemukan.")
    else:
        ev_seri = dfc.ringkasan_evaluasi_seri(wilayah, kolom)
        if ev_seri.empty:
            st.info(
                f"Pasangan **{dd.nama_tampil(wilayah)} — {dd.LABEL[kolom]}** tidak termasuk dalam evaluasi batch "
                f"karena jumlah observasi kurang dari {nu.BULAN_PENUH} bulan penuh."
            )
        else:
            st.markdown(f"#### Ringkasan Evaluasi: {dd.nama_tampil(wilayah)} ({dd.LABEL[kolom]})")
            tampil_ev = ev_seri.copy()
            tampil_ev["Orde Non-Musiman"] = tampil_ev.apply(lambda r: f"({int(r['p'])}, {int(r['d'])}, {int(r['q'])})", axis=1)
            tampil_ev["Orde Musiman"] = tampil_ev["model"].map(lambda m: str(nu.MODEL.get(m, (0, 0, 0, 0))))
            kol_tampil = [
                "model", "Orde Non-Musiman", "Orde Musiman", "AIC", "LB_p12",
                "MAE_model", "RMSE_model", "MAPE_model", "MAPE_naive",
                "MAPE_ro_model", "MAPE_ro_naive", "lebih_baik_dari_naive",
            ]
            kol_tampil = [c for c in kol_tampil if c in tampil_ev.columns]
            st.dataframe(tampil_ev[kol_tampil].round(4), hide_index=True, width="stretch")

            # Grafik Actual vs Predicted pada periode uji
            orde_seri = (int(ev_seri.loc[0, "p"]), int(ev_seri.loc[0, "d"]), int(ev_seri.loc[0, "q"]))
            _, df_holdout = dfc.hitung_fitted_dan_holdout(wilayah, kolom, orde_seri)
            if not df_holdout.empty:
                st.plotly_chart(
                    ch.grafik_holdout(
                        df_holdout,
                        dd.nama_tampil(wilayah),
                        dd.LABEL[kolom],
                        mode_model=mode_model,
                        show_naive=show_naive,
                    ),
                    width="stretch",
                )

            # Catatan Diagnostik Residual (Ljung-Box) secara objektif
            lb_msgs = []
            for _, r in ev_seri.iterrows():
                status_lb = (
                    "residual bersifat white-noise (p ≥ 0.05)"
                    if r["LB_p12"] >= 0.05
                    else "masih terdapat autokorelasi residual pada lag 12 (p < 0.05)"
                )
                lb_msgs.append(f"<b>{r['model']}</b>: Ljung-Box p-value = {r['LB_p12']:.4f} ({status_lb})")
            sty.catatan(
                "<b>Catatan Diagnostik Residual & Akurasi:</b> " + " | ".join(lb_msgs) + ". "
                "Secara ekonometrika, model dengan diagnostik residual atau AIC lebih baik pada data latih "
                "tidak selalu menghasilkan MAPE hold-out terkecil karena dinamika guncangan harga komoditas di periode uji."
            )
            st.write("")

        sty.bagian_judul("Perbandingan Performa Lintas Provinsi & Kategori")
        ev_kat = ev_all[ev_all["kategori"] == kolom]
        g1, g2 = st.columns(2)
        with g1:
            st.plotly_chart(ch.distribusi_mape_provinsi(ev_kat, mode_model=mode_model), width="stretch")
        with g2:
            st.plotly_chart(ch.perbandingan_mape_kategori(ev_all, mode_model=mode_model), width="stretch")

# ---------------------------------------------------------------------- TAB 5
with tab5:
    sty.bagian_judul(
        "Peramalan Indeks NTP ke Depan",
        f"Menampilkan proyeksi {horizon} bulan ke depan dengan model {mode_model} berdasarkan seluruh data historis.",
    )

    df_fc, sumber_fc, info_order = dfc.ambil_forecast_seri(wilayah, kolom, horizon=horizon)
    hist_series = nu.ambil_seri(df, wilayah, kolom, "full")

    if df_fc.empty or hist_series.empty:
        st.warning(
            f"Data historis untuk {dd.nama_tampil(wilayah)} — {dd.LABEL[kolom]} tidak mencukupi untuk pemodelan ARIMA/SARIMA."
        )
    else:
        if sumber_fc == "csv_notebook":
            sty.badge_sumber("Sumber Proyeksi: Hasil tervalidasi dari pipeline notebook (output/forecast.csv)")
        else:
            sty.badge_sumber("Sumber Proyeksi: Dihitung secara interaktif menggunakan fungsi resmi src/ntp_utils.py")

        # Tampilkan ringkasan orde model aktif
        if info_order:
            cols_info = st.columns(len(info_order))
            for idx, (m_name, meta) in enumerate(info_order.items()):
                with cols_info[idx]:
                    mape_txt = f" | MAPE Hold-out: {meta['MAPE_model']:.2f}%" if "MAPE_model" in meta else ""
                    sty.kartu_kpi(
                        f"Spesifikasi {m_name}",
                        f"ARIMA{meta['order']} × {meta['seasonal_order']}",
                        f"AIC: {meta['AIC']:.1f}{mape_txt}",
                        aksen="#648A76" if m_name == "ARIMA" else "#A99BC5",
                    )
            st.write("")

        # Siapkan lapisan opsional (Fitted & Naive)
        orde_utama = next(iter(info_order.values()))["order"] if info_order else (1, 1, 1)
        df_fitted, _ = dfc.hitung_fitted_dan_holdout(wilayah, kolom, orde_utama)

        periode_fc_unik = sorted(df_fc["periode"].unique())
        df_naive = dfc.buat_seri_naive(hist_series, periode_fc_unik) if show_naive else pd.DataFrame()

        st.plotly_chart(
            ch.grafik_forecast_interaktif(
                hist_series=hist_series,
                df_fc=df_fc,
                nama_wilayah=dd.nama_tampil(wilayah),
                label_kat=dd.LABEL[kolom],
                mode_model=mode_model,
                show_ci=show_ci,
                show_naive=show_naive,
                show_fitted=show_fitted,
                df_fitted=df_fitted,
                df_naive=df_naive,
            ),
            width="stretch",
        )

        # Filter tabel sesuai pilihan mode_model
        df_fc_tampil = df_fc.copy()
        if mode_model in ("ARIMA", "SARIMA"):
            df_fc_tampil = df_fc_tampil[df_fc_tampil["model"] == mode_model]

        if show_naive and not df_naive.empty:
            df_fc_tampil = df_fc_tampil.merge(df_naive, on="periode", how="left")

        df_fc_tampil["Periode"] = df_fc_tampil["periode"].map(dd.label_periode)
        kol_tabel = ["Periode", "model", "forecast", "batas_bawah", "batas_atas"]
        if "naive" in df_fc_tampil.columns:
            kol_tabel.append("naive")

        rename_map = {
            "model": "Model",
            "forecast": "Proyeksi NTP",
            "batas_bawah": "Batas Bawah (95% CI)",
            "batas_atas": "Batas Atas (95% CI)",
            "naive": "Baseline Naive",
        }
        st.markdown("#### Tabel Hasil Peramalan")
        st.dataframe(
            df_fc_tampil[kol_tabel].rename(columns=rename_map).round(2),
            hide_index=True,
            width="stretch",
        )

        st.download_button(
            "Unduh Hasil Forecasting (CSV)",
            df_fc_tampil.drop(columns=["Periode"]).to_csv(index=False).encode("utf-8"),
            file_name=f"forecast_{wilayah.lower().replace(' ', '_')}_{kolom}_{horizon}bln.csv",
            mime="text/csv",
        )

# ---------------------------------------------------------------------- TAB 6
with tab6:
    sty.bagian_judul(
        "Sintesis Temuan & Kesimpulan Analitis",
        "Dirangkum secara dinamis berdasarkan data historis aktual dan hasil evaluasi seluruh model.",
    )

    # Hitung statistik aktual untuk narasi kesimpulan
    nas_df = df[df["provinsi"] == dd.NASIONAL].sort_values("periode")
    ntp_awal = nas_df["petani"].iloc[0]
    ntp_akhir = nas_df["petani"].iloc[-1]
    pct_total = (ntp_akhir / ntp_awal - 1) * 100

    ev_prov = ev_all[ev_all["provinsi"] != dd.NASIONAL] if not ev_all.empty else pd.DataFrame()
    mape_arima = ev_prov[ev_prov["model"] == "ARIMA"]["MAPE_model"].mean() if len(ev_prov) else np.nan
    mape_sarima = ev_prov[ev_prov["model"] == "SARIMA"]["MAPE_model"].mean() if len(ev_prov) else np.nan
    mape_naive = ev_prov[ev_prov["model"] == "ARIMA"]["MAPE_naive"].mean() if len(ev_prov) else np.nan
    win_arima = (ev_prov[ev_prov["model"] == "ARIMA"]["lebih_baik_dari_naive"].mean() * 100) if len(ev_prov) else np.nan
    win_sarima = (ev_prov[ev_prov["model"] == "SARIMA"]["lebih_baik_dari_naive"].mean() * 100) if len(ev_prov) else np.nan

    c_left, c_right = st.columns(2)
    with c_left:
        st.markdown("#### 1. Insight Utama & Tren Historis NTP")
        st.markdown(
            f"- **Lintasan Kesejahteraan Petani Nasional:** Sepanjang periode "
            f"**{dd.label_periode(nas_df['periode'].min())}** hingga **{dd.label_periode(nas_df['periode'].max())}**, "
            f"NTP Petani (gabungan) nasional bergerak dari **{ntp_awal:.2f}** menjadi **{ntp_akhir:.2f}** "
            f"(perubahan kumulatif **{pct_total:+.2f}%**).\n"
            f"- **Disparitas Antarprovinsi:** Pada bulan acuan **{dd.label_periode(periode)}**, terdapat **{n100} dari {len(tbl)} provinsi** "
            f"yang berada pada zona surplus daya tukar (NTP ≥ 100) untuk kategori **{dd.LABEL[kolom]}**.\n"
            "- **Karakteristik Subsektor:** Subsektor hortikultura menunjukkan volatilitas bulanan tertinggi akibat "
            "sensitivitas pasokan musiman dan cuaca, sedangkan subsektor tanaman pangan dan peternakan cenderung lebih stabil."
        )

        st.markdown("#### 2. Perbandingan Performa Model")
        if not ev_prov.empty:
            st.markdown(
                f"- **Akurasi Hold-Out Lintas Provinsi:** Rata-rata MAPE model **ARIMA** sebesar **{mape_arima:.2f}%** "
                f"dan **SARIMA** sebesar **{mape_sarima:.2f}%**, dibandingkan baseline **Naive** sebesar **{mape_naive:.2f}%**.\n"
                f"- **Tingkat Keunggulan terhadap Naive:** ARIMA mengungguli model Naive pada **{win_arima:.1f}%** seri provinsi-kategori, "
                f"sedangkan SARIMA mengungguli Naive pada **{win_sarima:.1f}%** seri.\n"
                "- **Implikasi Pemodelan:** Penambahan komponen musiman tetap `(1,0,1,12)` pada SARIMA membantu menangkap pola siklikal "
                "pada komoditas tertentu, namun pada seri dengan tren kuat atau guncangan struktural, spesifikasi ARIMA non-musiman yang lebih parsimoni sering kali lebih kompetitif."
            )
        else:
            st.info("Data evaluasi belum dimuat.")

    with c_right:
        st.markdown("#### 3. Keterbatasan Analisis")
        st.markdown(
            "- **Komposisi Indeks Gabungan:** Indeks *Petani (gabungan)* mencakup bobot subsektor yang berbeda antarprovinsi, "
            "sehingga perbandingan peringkat lintas wilayah lebih presisi jika dilakukan pada tingkat subsektor.\n"
            "- **Kelengkapan Seri Wilayah Pemekaran:** Beberapa provinsi baru (seperti wilayah pemekaran di Papua) memiliki seri historis "
            "yang lebih pendek dari 83 bulan sehingga tidak diikutsertakan dalam evaluasi hold-out 12 bulan.\n"
            "- **Model Univariat:** ARIMA dan SARIMA memproyeksikan NTP semata-mata dari pola historisnya sendiri tanpa memasukkan "
            "variabel eksogen (seperti curah hujan, harga pupuk, atau kebijakan harga pembelian pemerintah)."
        )

        st.markdown("#### 4. Rekomendasi Pengembangan")
        st.markdown(
            "- **Pemodelan Multivariat (ARIMAX / Prophet / Machine Learning):** Menambahkan variabel eksogen agroklimat dan indeks harga "
            "komoditas global untuk meningkatkan akurasi pada subsektor bervolatilitas tinggi seperti hortikultura dan perkebunan.\n"
            "- **Dekomposisi It dan Ib:** Memisahkan analisis antara Indeks Harga yang Diterima Petani ($I_t$) dan Indeks Harga yang Dibayar "
            "Petani ($I_b$) agar pembuat kebijakan dapat mengidentifikasi apakah penurunan NTP dipicu oleh jatuhnya harga jual panen atau kenaikan biaya konsumsi/produksi."
        )