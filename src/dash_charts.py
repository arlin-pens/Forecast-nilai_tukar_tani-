"""Fungsi grafik Plotly untuk dashboard NTP (palet editorial lembut, hover terpadu, acuan 100)."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import dash_data as dd

TEKS = "#343D3A"
GRID = "#E7E2D7"
SAGE = "#648A76"
TERRACOTTA = "#C98272"
MUTED_BLUE = "#8AA6BD"
LAVENDER = "#A99BC5"
SAND = "#D8BE94"

# Skala divergen lembut: terracotta lembut -> krem netral -> hijau sage mint
SKALA_DIVERGEN = [[0.0, "#C98272"], [0.5, "#F5F2EB"], [1.0, "#648A76"]]


def _tata(fig, tinggi=380, legenda=True):
    fig.update_layout(
        height=tinggi,
        margin=dict(l=12, r=12, t=44, b=14),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Plus Jakarta Sans, Segoe UI, Arial, sans-serif", color=TEKS, size=12.5),
        hovermode="x unified",
        showlegend=legenda,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        title=dict(font=dict(size=14.5, color=TEKS), x=0.0, xanchor="left"),
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False)
    fig.update_yaxes(gridcolor=GRID, zeroline=False)
    return fig


def _acuan(fig, y=100, row=None, col=None, teks="Batas Impas (100)"):
    kw = dict(row=row, col=col) if row else {}
    fig.add_hline(
        y=y,
        line_dash="dash",
        line_color="#8C9692",
        line_width=1.1,
        annotation_text=teks if not row else None,
        annotation_position="top right",
        annotation_font=dict(size=11, color="#67746F"),
        **kw,
    )


# ----------------------------------------------------------------- Ringkasan
def peta_gelembung(t, judul):
    t = t[t["provinsi"].isin(dd.KOORDINAT)].copy()
    t["lat"] = t["provinsi"].map(lambda p: dd.KOORDINAT[p][0])
    t["lon"] = t["provinsi"].map(lambda p: dd.KOORDINAT[p][1])
    t["status"] = np.where(t["nilai"] >= 100, "Surplus (≥ 100)", "Defisit (< 100)")
    sebar = max(abs(t["nilai"] - 100).max(), 1) if len(t) else 1

    fig = go.Figure(
        go.Scattergeo(
            lat=t["lat"],
            lon=t["lon"],
            mode="markers",
            marker=dict(
                size=16,
                color=t["nilai"],
                colorscale=SKALA_DIVERGEN,
                cmin=100 - sebar,
                cmax=100 + sebar,
                cmid=100,
                line=dict(width=1.3, color="#FFFFFF"),
                colorbar=dict(title="Indeks NTP", thickness=11, len=0.72),
            ),
            customdata=np.stack([t["nama"], t["nilai"], t["status"]], axis=-1),
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>"
                "Nilai NTP: <b>%{customdata[1]:.2f}</b><br>"
                "Status: %{customdata[2]}<extra></extra>"
            ),
        )
    )
    fig.update_geos(
        resolution=50,
        showcountries=True,
        countrycolor="#D6D0C2",
        showland=True,
        landcolor="#EFECE4",
        showocean=True,
        oceancolor="#E7EFF2",
        lataxis_range=[-12, 7.5],
        lonaxis_range=[94, 142],
        projection_type="mercator",
        showframe=False,
        coastlinecolor="#C8C1B2",
    )
    fig.update_layout(
        title=judul,
        height=430,
        margin=dict(l=0, r=0, t=42, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color=TEKS),
        title_font=dict(size=14.5),
        title_x=0.0,
    )
    return fig


def batang_peringkat(t, n=10, atas=True, judul=""):
    d = t.sort_values("nilai", ascending=not atas).head(n)
    d = d.sort_values("nilai", ascending=atas)
    fig = go.Figure(
        go.Bar(
            x=d["nilai"],
            y=d["nama"],
            orientation="h",
            text=d["nilai"].round(2),
            textposition="outside",
            cliponaxis=False,
            marker=dict(color=SAGE if atas else TERRACOTTA, line=dict(width=0)),
            hovertemplate="<b>%{y}</b><br>NTP: %{x:.2f}<extra></extra>",
        )
    )
    fig.add_vline(x=100, line_dash="dash", line_color="#8C9692", line_width=1)
    if len(d):
        fig.update_xaxes(range=[min(d["nilai"].min() * 0.92, 92), d["nilai"].max() * 1.07])
    fig.update_layout(title=judul, xaxis_title="Indeks NTP (2018=100)")
    return _tata(fig, tinggi=390, legenda=False).update_layout(hovermode="closest")


def batang_jarak_100(t, judul=""):
    d = t.assign(jarak=t["nilai"] - 100).sort_values("jarak")
    warna = np.where(d["jarak"] >= 0, SAGE, TERRACOTTA)
    fig = go.Figure(
        go.Bar(
            x=d["jarak"],
            y=d["nama"],
            orientation="h",
            marker=dict(color=warna),
            text=[f"{v:+.1f}" for v in d["jarak"]],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>Selisih dari 100: %{x:+.2f} poin<extra></extra>",
        )
    )
    fig.add_vline(x=0, line_color="#8C9692", line_width=1.1)
    fig.update_layout(title=judul, xaxis_title="Selisih terhadap batas impas 100 (poin indeks)")
    return _tata(fig, tinggi=max(400, 22 * len(d) + 80), legenda=False).update_layout(hovermode="closest")


def tren_nasional(df, kolom_aktif):
    n = df[df["provinsi"] == dd.NASIONAL].set_index("periode")
    fig = go.Figure()
    for k in kolom_aktif:
        perikanan = k in ("nelayan", "pembudidaya_ikan", "perikanan_gabungan")
        fig.add_trace(
            go.Scatter(
                x=n.index,
                y=n[k],
                name=dd.LABEL[k],
                mode="lines",
                line=dict(
                    color=dd.WARNA[k],
                    width=3.0 if k == "petani" else 1.8,
                    dash="dash" if perikanan else "solid",
                ),
                hovertemplate="%{y:.2f}",
            )
        )
    _acuan(fig)
    fig.update_layout(
        title="Tren Historis NTP Nasional per Kategori (garis putus = subsektor perikanan)",
        yaxis_title="Indeks NTP (2018=100)",
    )
    fig.update_xaxes(rangeslider=dict(visible=True, thickness=0.06))
    return _tata(fig, tinggi=445)


# --------------------------------------------------------------- Pertumbuhan
def garis_pertumbuhan(gp, gn, nama_p, bandingkan):
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.10,
        row_heights=[0.55, 0.45],
        subplot_titles=(
            "Pertumbuhan Tahunan (y-on-y, %)",
            "Pertumbuhan Bulanan (m-to-m, %)",
        ),
    )
    fig.add_trace(
        go.Scatter(
            x=gp["periode"],
            y=gp["y_on_y"],
            name=nama_p,
            mode="lines",
            line=dict(color=SAGE, width=2.6),
            hovertemplate="%{y:.2f}%",
        ),
        1,
        1,
    )
    if bandingkan is not None:
        fig.add_trace(
            go.Scatter(
                x=gn["periode"],
                y=gn["y_on_y"],
                name="Indonesia (nasional)",
                mode="lines",
                line=dict(color=MUTED_BLUE, width=2.0, dash="dash"),
                hovertemplate="%{y:.2f}%",
            ),
            1,
            1,
        )
    warna = np.where(gp["m_to_m"].fillna(0) >= 0, SAGE, TERRACOTTA)
    fig.add_trace(
        go.Bar(
            x=gp["periode"],
            y=gp["m_to_m"],
            name=f"{nama_p} (m-to-m)",
            marker=dict(color=warna),
            hovertemplate="%{y:.2f}%",
            showlegend=False,
        ),
        2,
        1,
    )
    fig.add_hline(y=0, line_color="#8C9692", line_width=1)
    fig.update_yaxes(ticksuffix="%")
    return _tata(fig, tinggi=520)


def heatmap_yoy(gp_all, n_bulan):
    p = gp_all.pivot(index="provinsi", columns="periode", values="y_on_y")
    p = p.iloc[:, -n_bulan:].dropna(how="all")
    p.index = [dd.nama_tampil(i) for i in p.index]
    batas = float(np.nanmax(np.abs(p.values))) if p.size else 1
    teks = np.round(p.values, 1).astype(object) if n_bulan <= 12 else None
    fig = go.Figure(
        go.Heatmap(
            z=p.values,
            x=[dd.label_periode(c) for c in p.columns],
            y=p.index,
            colorscale=SKALA_DIVERGEN,
            zmid=0,
            zmin=-batas,
            zmax=batas,
            text=teks,
            texttemplate="%{text}" if teks is not None else None,
            colorbar=dict(title="y-on-y (%)", thickness=11),
            hovertemplate="<b>%{y}</b><br>%{x}: %{z:.2f}%<extra></extra>",
        )
    )
    fig.update_yaxes(autorange="reversed")
    fig.update_layout(title="Heatmap Pertumbuhan Tahunan (y-on-y) Antarprovinsi")
    return _tata(fig, tinggi=max(430, 20 * len(p) + 80), legenda=False).update_layout(hovermode="closest")


# ------------------------------------------------------------------ Dataset & EDA
def heatmap_ketersediaan(df):
    c = df.groupby("provinsi")[dd.KOLOM_NTP].count()
    c.index = [dd.nama_tampil(i) for i in c.index]
    fig = go.Figure(
        go.Heatmap(
            z=c.values,
            x=[dd.LABEL[k] for k in c.columns],
            y=c.index,
            colorscale=[[0, "#F3DFDA"], [1, SAGE]],
            text=c.values,
            texttemplate="%{text}",
            showscale=False,
            hovertemplate="<b>%{y}</b> | %{x}: %{z} bulan<extra></extra>",
        )
    )
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(tickangle=-25)
    fig.update_layout(title="Kelengkapan Observasi per Wilayah dan Kategori (Jumlah Bulan)")
    return _tata(fig, tinggi=max(520, 21 * len(c) + 120), legenda=False).update_layout(hovermode="closest")


def boxplot_kategori(df):
    d = dd.ke_panjang(df[df["provinsi"] != dd.NASIONAL])
    fig = go.Figure()
    for k in dd.KOLOM_NTP:
        fig.add_trace(
            go.Box(
                y=d.loc[d["kategori"] == k, "ntp"],
                name=dd.LABEL[k],
                marker_color=dd.WARNA[k],
                boxmean=True,
                marker_size=3,
            )
        )
    _acuan(fig)
    fig.update_layout(
        title="Sebaran Indeks NTP per Kategori (Provinsi × Periode)",
        yaxis_title="Indeks NTP (2018=100)",
    )
    fig.update_xaxes(tickangle=-25)
    return _tata(fig, tinggi=420, legenda=False).update_layout(hovermode="closest")


def histogram_level(df, kolom):
    d = df[df["provinsi"] != dd.NASIONAL][kolom].dropna()
    fig = go.Figure(
        go.Histogram(
            x=d,
            nbinsx=40,
            marker=dict(color=dd.WARNA[kolom], line=dict(color="#FFFFFF", width=0.6)),
            opacity=0.9,
            hovertemplate="Indeks %{x}: %{y} observasi<extra></extra>",
        )
    )
    fig.add_vline(x=100, line_dash="dash", line_color="#8C9692", line_width=1.1)
    fig.update_layout(
        title=f"Distribusi Level NTP: {dd.LABEL[kolom]}",
        xaxis_title="Indeks NTP (2018=100)",
        yaxis_title="Frekuensi Observasi",
    )
    return _tata(fig, tinggi=350, legenda=False).update_layout(hovermode="closest")


def histogram_perubahan(chg, kolom):
    x = chg[chg["provinsi"] != dd.NASIONAL][kolom].dropna()
    q1, q99 = x.quantile([0.01, 0.99])
    fig = go.Figure(
        go.Histogram(
            x=x[x.between(q1, q99)],
            nbinsx=45,
            marker=dict(color=dd.WARNA[kolom], line=dict(color="#FFFFFF", width=0.6)),
            opacity=0.9,
            hovertemplate="Perubahan %{x:.2f}%: %{y} observasi<extra></extra>",
        )
    )
    fig.add_vline(x=0, line_dash="dash", line_color="#8C9692", line_width=1)
    fig.update_layout(
        title=f"Distribusi Perubahan Bulanan (%): {dd.LABEL[kolom]} (persentil 1%–99%)",
        xaxis_title="Perubahan Bulanan m-to-m (%)",
        yaxis_title="Frekuensi Observasi",
    )
    return _tata(fig, tinggi=350, legenda=False).update_layout(hovermode="closest")


def heatmap_volatilitas(chg):
    c = chg[chg["provinsi"] != dd.NASIONAL].copy()
    c["tahun"] = c["periode"].dt.year
    v = c.groupby(["tahun", "provinsi"])[dd.KOLOM_NTP].std().groupby(level=0).median()
    fig = go.Figure(
        go.Heatmap(
            z=v.T.values,
            x=[str(t) for t in v.index],
            y=[dd.LABEL[k] for k in v.columns],
            colorscale=[[0, "#F5F2EB"], [1, TERRACOTTA]],
            text=np.round(v.T.values, 2),
            texttemplate="%{text}",
            colorbar=dict(title="SD (%)", thickness=11),
            hovertemplate="<b>%{y}</b> | Tahun %{x}: SD %{z:.2f}%<extra></extra>",
        )
    )
    fig.update_yaxes(autorange="reversed")
    fig.update_layout(title="Volatilitas Tahunan: Median SD Perubahan Bulanan Lintas Provinsi")
    return _tata(fig, tinggi=360, legenda=False).update_layout(hovermode="closest")


def heatmap_korelasi(chg):
    n = chg[chg["provinsi"] == dd.NASIONAL].set_index("periode")[dd.KOLOM_NTP].dropna()
    k = n.corr()
    fig = go.Figure(
        go.Heatmap(
            z=k.values,
            x=[dd.LABEL[c] for c in k.columns],
            y=[dd.LABEL[c] for c in k.index],
            zmin=-1,
            zmax=1,
            colorscale=SKALA_DIVERGEN,
            text=np.round(k.values, 2),
            texttemplate="%{text}",
            colorbar=dict(title="Korelasi r", thickness=11),
            hovertemplate="%{y} × %{x}: r = %{z:.2f}<extra></extra>",
        )
    )
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(tickangle=-25)
    fig.update_layout(title="Korelasi Perubahan Bulanan Antar Kategori (Agregat Nasional)")
    return _tata(fig, tinggi=420, legenda=False).update_layout(hovermode="closest")


# --------------------------------------------------------- Model & Evaluasi
def grafik_holdout(df_holdout, nama_wilayah, label_kat, mode_model="Bandingkan", show_naive=True):
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df_holdout["periode"],
            y=df_holdout["aktual"],
            name="Aktual (Data Uji)",
            mode="lines+markers",
            line=dict(color=TEKS, width=2.8),
            marker=dict(size=6),
            hovertemplate="%{y:.2f}",
        )
    )
    if mode_model in ("ARIMA", "Bandingkan") and "ARIMA" in df_holdout.columns:
        fig.add_trace(
            go.Scatter(
                x=df_holdout["periode"],
                y=df_holdout["ARIMA"],
                name="Prediksi ARIMA",
                mode="lines+markers",
                line=dict(color=SAGE, width=2.3),
                marker=dict(size=5),
                hovertemplate="%{y:.2f}",
            )
        )
    if mode_model in ("SARIMA", "Bandingkan") and "SARIMA" in df_holdout.columns:
        fig.add_trace(
            go.Scatter(
                x=df_holdout["periode"],
                y=df_holdout["SARIMA"],
                name="Prediksi SARIMA",
                mode="lines+markers",
                line=dict(color=LAVENDER, width=2.3, dash="dot"),
                marker=dict(size=5),
                hovertemplate="%{y:.2f}",
            )
        )
    if show_naive and "naive" in df_holdout.columns:
        fig.add_trace(
            go.Scatter(
                x=df_holdout["periode"],
                y=df_holdout["naive"],
                name="Baseline Naive",
                mode="lines",
                line=dict(color=SAND, width=2.0, dash="dash"),
                hovertemplate="%{y:.2f}",
            )
        )
    _acuan(fig, teks="Acuan 100")
    fig.update_layout(
        title=f"Evaluasi Hold-Out: Aktual vs Prediksi — {nama_wilayah} ({label_kat})",
        yaxis_title="Indeks NTP (2018=100)",
    )
    return _tata(fig, tinggi=390)


def distribusi_mape_provinsi(ev_kat, mode_model="Bandingkan"):
    d = ev_kat[ev_kat["provinsi"] != dd.NASIONAL].copy()
    if mode_model in ("ARIMA", "SARIMA"):
        d = d[d["model"] == mode_model]
    fig = go.Figure()
    warna_map = {"ARIMA": SAGE, "SARIMA": LAVENDER}
    for mod in d["model"].unique():
        sub = d[d["model"] == mod]
        fig.add_trace(
            go.Box(
                y=sub["MAPE_model"],
                name=f"{mod} (Hold-Out)",
                marker_color=warna_map.get(mod, MUTED_BLUE),
                boxmean=True,
                customdata=sub["provinsi"].map(dd.nama_tampil),
                hovertemplate="<b>%{customdata}</b><br>MAPE: %{y:.2f}%<extra></extra>",
            )
        )
        if "MAPE_ro_model" in sub.columns and sub["MAPE_ro_model"].notna().any():
            fig.add_trace(
                go.Box(
                    y=sub["MAPE_ro_model"],
                    name=f"{mod} (Rolling-Origin)",
                    marker_color=MUTED_BLUE if mod == "ARIMA" else TERRACOTTA,
                    boxmean=True,
                    customdata=sub["provinsi"].map(dd.nama_tampil),
                    hovertemplate="<b>%{customdata}</b><br>MAPE RO: %{y:.2f}%<extra></extra>",
                )
            )
    fig.update_layout(
        title="Sebaran MAPE Antarprovinsi (Hold-Out vs Rolling-Origin)",
        yaxis_title="MAPE (%)",
    )
    return _tata(fig, tinggi=370, legenda=True).update_layout(hovermode="closest")


def perbandingan_mape_kategori(ev_all, mode_model="Bandingkan"):
    d = ev_all[ev_all["provinsi"] != dd.NASIONAL].copy()
    if mode_model in ("ARIMA", "SARIMA"):
        d = d[d["model"] == mode_model]
    agg = d.groupby(["kategori", "model"], as_index=False)["MAPE_model"].mean()
    agg["label_kat"] = agg["kategori"].map(dd.LABEL)
    fig = go.Figure()
    warna_map = {"ARIMA": SAGE, "SARIMA": LAVENDER}
    for mod in agg["model"].unique():
        sub = agg[agg["model"] == mod]
        fig.add_trace(
            go.Bar(
                x=sub["label_kat"],
                y=sub["MAPE_model"],
                name=mod,
                marker_color=warna_map.get(mod, MUTED_BLUE),
                text=sub["MAPE_model"].round(2),
                textposition="outside",
                hovertemplate="<b>%{x}</b><br>Rata-rata MAPE: %{y:.2f}%<extra></extra>",
            )
        )
    fig.update_layout(
        barmode="group",
        title="Rata-rata MAPE Hold-Out per Kategori Pelaku Usaha",
        yaxis_title="Rata-rata MAPE (%)",
    )
    fig.update_xaxes(tickangle=-20)
    return _tata(fig, tinggi=380)


# --------------------------------------------------------------- Forecasting
def grafik_forecast_interaktif(
    hist_series,
    df_fc,
    nama_wilayah,
    label_kat,
    mode_model="Bandingkan",
    show_ci=True,
    show_naive=True,
    show_fitted=False,
    df_fitted=None,
    df_naive=None,
):
    fig = go.Figure()

    # Tampilkan 36 bulan historis terakhir agar transisi ke forecast sangat jelas, dengan rangeslider penuh
    fig.add_trace(
        go.Scatter(
            x=hist_series.index,
            y=hist_series.values,
            name="Data Aktual (Historis)",
            mode="lines",
            line=dict(color=TEKS, width=2.5),
            hovertemplate="%{y:.2f}",
        )
    )

    # Garis Fitted / In-Sample (prediksi historis yang mengikuti data aktual)
    if show_fitted and df_fitted is not None and not df_fitted.empty:
        models_fit = ["ARIMA", "SARIMA"] if mode_model == "Bandingkan" else [mode_model]
        fit_colors = {"ARIMA": "#648A76", "SARIMA": "#A99BC5"}
        for mod in models_fit:
            sub_fit = df_fitted[df_fitted["model"] == mod].sort_values("periode")
            if not sub_fit.empty:
                fig.add_trace(
                    go.Scatter(
                        x=sub_fit["periode"],
                        y=sub_fit["fitted"],
                        name=f"Prediksi Historis ({mod})",
                        mode="lines",
                        line=dict(color=fit_colors.get(mod, MUTED_BLUE), width=1.8, dash="dash"),
                        opacity=0.85,
                        hovertemplate="%{y:.2f}",
                    )
                )

    # Model Forecast: ARIMA & SARIMA
    models_to_plot = ["ARIMA", "SARIMA"] if mode_model == "Bandingkan" else [mode_model]
    style_map = {
        "ARIMA": {"line": SAGE, "fill": "rgba(100, 138, 118, 0.16)", "dash": "solid"},
        "SARIMA": {"line": LAVENDER, "fill": "rgba(169, 155, 197, 0.18)", "dash": "solid"},
    }

    # Titik sambung dari observasi aktual terakhir agar garis tidak terputus secara visual
    last_date = hist_series.index[-1]
    last_val = float(hist_series.iloc[-1])

    for mod in models_to_plot:
        sub = df_fc[df_fc["model"] == mod].sort_values("periode")
        if sub.empty:
            continue
        st_cfg = style_map[mod]

        x_line = [last_date] + list(sub["periode"])
        y_line = [last_val] + list(sub["forecast"])

        if show_ci:
            fig.add_trace(
                go.Scatter(
                    x=list(sub["periode"]) + list(sub["periode"][::-1]),
                    y=list(sub["batas_atas"]) + list(sub["batas_bawah"][::-1]),
                    fill="toself",
                    fillcolor=st_cfg["fill"],
                    line=dict(color="rgba(255,255,255,0)"),
                    hoverinfo="skip",
                    name=f"CI 95% {mod}",
                    showlegend=True,
                )
            )

        fig.add_trace(
            go.Scatter(
                x=x_line,
                y=y_line,
                name=f"Forecast {mod}",
                mode="lines+markers",
                line=dict(color=st_cfg["line"], width=2.8, dash=st_cfg["dash"]),
                marker=dict(size=6),
                hovertemplate="%{y:.2f}",
            )
        )

    # Garis Baseline Naive
    if show_naive and df_naive is not None and not df_naive.empty:
        x_nv = [last_date] + list(df_naive["periode"])
        y_nv = [last_val] + list(df_naive["naive"])
        fig.add_trace(
            go.Scatter(
                x=x_nv,
                y=y_nv,
                name="Pembanding Naive",
                mode="lines",
                line=dict(color=SAND, width=2.2, dash="dash"),
                hovertemplate="%{y:.2f}",
            )
        )

    # Garis vertikal batas mulai peramalan
    fig.add_vline(
        x=last_date.timestamp() * 1000,
        line_dash="dot",
        line_color="#8C9692",
        line_width=1.2,
    )
    _acuan(fig, teks="Batas Impas (100)")
    fig.update_layout(
        title=f"Proyeksi NTP {nama_wilayah} — {label_kat}",
        yaxis_title="Indeks NTP (2018=100)",
    )
    fig.update_xaxes(rangeslider=dict(visible=True, thickness=0.05))
    return _tata(fig, tinggi=470)