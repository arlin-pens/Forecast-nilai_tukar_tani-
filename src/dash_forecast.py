"""Integrasi hasil model ARIMA, SARIMA, dan Naive dari ntp_utils.py dan output notebook."""
import numpy as np
import pandas as pd
import streamlit as st

import ntp_utils as nu
import dash_data as dd


@st.cache_data(show_spinner=False)
def ringkasan_evaluasi_seri(provinsi, kolom):
    """Mengambil baris evaluasi ARIMA & SARIMA untuk pasangan (provinsi, kategori)."""
    ev = dd.muat_evaluasi()
    if ev.empty:
        return pd.DataFrame()
    sub = ev[(ev["provinsi"] == provinsi) & (ev["kategori"] == kolom)].copy()
    return sub.sort_values("model").reset_index(drop=True)


@st.cache_data(show_spinner=False)
def ambil_forecast_seri(provinsi, kolom, horizon=12):
    """
    Mengambil hasil forecast dari output/forecast.csv (jika tersedia),
    atau menghitung ulang via ntp_utils.py jika seri tidak ada di CSV.
    Mengembalikan tuple: (df_fc, sumber_str, info_order_dict).
    """
    fc_all = dd.muat_forecast()
    ev_seri = ringkasan_evaluasi_seri(provinsi, kolom)

    info_order = {}
    if not ev_seri.empty:
        for _, r in ev_seri.iterrows():
            info_order[r["model"]] = {
                "order": (int(r["p"]), int(r["d"]), int(r["q"])),
                "seasonal_order": nu.MODEL.get(r["model"], (0, 0, 0, 0)),
                "AIC": float(r["AIC"]),
                "LB_p12": float(r["LB_p12"]),
                "MAPE_model": float(r["MAPE_model"]),
                "MAPE_naive": float(r["MAPE_naive"]),
                "MAPE_ro_model": float(r["MAPE_ro_model"]) if "MAPE_ro_model" in r and pd.notna(r["MAPE_ro_model"]) else np.nan,
                "MAPE_ro_naive": float(r["MAPE_ro_naive"]) if "MAPE_ro_naive" in r and pd.notna(r["MAPE_ro_naive"]) else np.nan,
                "lebih_baik_dari_naive": bool(r["lebih_baik_dari_naive"]),
            }

    if not fc_all.empty:
        sub = fc_all[(fc_all["provinsi"] == provinsi) & (fc_all["kategori"] == kolom)].copy()
        if not sub.empty:
            sub = (
                sub.sort_values(["model", "periode"])
                .groupby("model", as_index=False)
                .head(horizon)
                .reset_index(drop=True)
            )
            return sub, "csv_notebook", info_order

    # Fallback: hitung langsung menggunakan fungsi resmi dari ntp_utils.py
    df_panel = nu.load_data()
    full = nu.ambil_seri(df_panel, provinsi, kolom, "full")
    train = nu.ambil_seri(df_panel, provinsi, kolom, "train")
    if len(train) < 24:
        return pd.DataFrame(), "data_kurang", info_order

    d = nu.tentukan_d(train)
    order, _ = nu.pilih_orde(train, d)
    rows = []
    for mod in ("ARIMA", "SARIMA"):
        df_m = nu.forecast_ke_depan(df_panel, provinsi, kolom, order, h=horizon, model=mod)
        df_m["provinsi"] = provinsi
        df_m["kategori"] = kolom
        df_m["model"] = mod
        rows.append(df_m)
        if mod not in info_order:
            fit_tr = nu.fit_arima(train, order, mod)
            info_order[mod] = {
                "order": order,
                "seasonal_order": nu.MODEL[mod],
                "AIC": float(fit_tr.aic),
                "LB_p12": float(nu.ljung_box(fit_tr)["lb_pvalue"].iloc[0]),
            }
    res = pd.concat(rows, ignore_index=True)
    return res, "interaktif_utils", info_order


@st.cache_data(show_spinner=False)
def hitung_fitted_dan_holdout(provinsi, kolom, order_tuple):
    """
    Menghasilkan:
    1. Garis fitted in-sample pada seluruh data (memakai orde identik dengan notebook).
    2. Prediksi periode hold-out (periode > CUTOFF) vs aktual vs naive untuk Tab Evaluasi.
    """
    df_panel = nu.load_data()
    full = nu.ambil_seri(df_panel, provinsi, kolom, "full")
    train = nu.ambil_seri(df_panel, provinsi, kolom, "train")
    test = nu.ambil_seri(df_panel, provinsi, kolom, "test")

    if len(full) < 24:
        return pd.DataFrame(), pd.DataFrame()

    order = tuple(int(v) for v in order_tuple)
    d = order[1]

    # 1. Fitted pada full series (selaras dengan forecast_ke_depan di ntp_utils.py)
    fitted_rows = []
    for mod in ("ARIMA", "SARIMA"):
        try:
            fit_full = nu.fit_arima(full, order, mod)
            fv = fit_full.fittedvalues.iloc[d:]  # buang d observasi awal yang terdiferensiasi
            fitted_rows.append(
                pd.DataFrame({"periode": fv.index, "fitted": fv.values, "model": mod})
            )
        except Exception:
            continue
    df_fitted = pd.concat(fitted_rows, ignore_index=True) if fitted_rows else pd.DataFrame()

    # 2. Hold-out validation (latih <= CUTOFF, uji > CUTOFF)
    holdout_rows = []
    if len(test) > 0 and len(train) >= 24:
        naive_val = float(train.iloc[-1])
        base = pd.DataFrame({
            "periode": test.index,
            "aktual": test.values,
            "naive": np.repeat(naive_val, len(test)),
        })
        for mod in ("ARIMA", "SARIMA"):
            try:
                fit_tr = nu.fit_arima(train, order, mod)
                pred = fit_tr.forecast(steps=len(test))
                base[mod] = pred.values
            except Exception:
                base[mod] = np.nan
        holdout_rows = base

    return df_fitted, pd.DataFrame(holdout_rows)


def buat_seri_naive(full_series, periode_forecast):
    """Menghasilkan forecast naive (nilai observasi terakhir sebagai proyeksi datar)."""
    if full_series.empty or len(periode_forecast) == 0:
        return pd.DataFrame()
    last_val = float(full_series.iloc[-1])
    return pd.DataFrame({
        "periode": pd.to_datetime(periode_forecast),
        "naive": np.repeat(last_val, len(periode_forecast)),
    })