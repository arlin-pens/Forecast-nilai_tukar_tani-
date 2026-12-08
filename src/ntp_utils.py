"""
ntp_utils.py
Satu sumber logika untuk notebook (Forecast_NTP.ipynb) dan dashboard (app.py).
Semua keputusan model (d, orde p/q) diambil HANYA dari data latih.
"""
from pathlib import Path
import itertools
import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import adfuller, kpss
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.stats.diagnostic import acorr_ljungbox

# ------------------------------------------------------------------ path
ROOT = Path(__file__).resolve().parents[1]          # folder Projek_UAS
FILE_DATA = ROOT / "data" / "processed" / "ntp_panel.xlsx"
DIR_OUTPUT = ROOT / "output"
DIR_GAMBAR = DIR_OUTPUT / "gambar"

# ------------------------------------------------------------------ konstanta
KOLOM_NTP = ["petani", "tanaman_pangan", "hortikultura", "perkebunan",
             "peternakan", "nelayan", "pembudidaya_ikan", "perikanan_gabungan"]
LABEL = {"petani": "Petani (gabungan)", "tanaman_pangan": "Tanaman Pangan",
         "hortikultura": "Hortikultura", "perkebunan": "Perkebunan",
         "peternakan": "Peternakan", "nelayan": "Nelayan",
         "pembudidaya_ikan": "Pembudidaya Ikan",
         "perikanan_gabungan": "Perikanan (gabungan)"}

MULAI = "2020-01-01"     # awal seri utama
CUTOFF = "2025-11-01"    # bulan terakhir data latih
BULAN_PENUH = 83         # Jan 2020 - Nov 2026
MAX_P, MAX_Q = 2, 2      # ruang pencarian orde ARIMA
ALPHA = 0.05
MUSIMAN = (1, 0, 1, 12)  # komponen musiman SARIMA (P, D, Q, m)
MODEL = {"ARIMA": (0, 0, 0, 0), "SARIMA": MUSIMAN}


# ================================================================== data
def load_data(file=FILE_DATA):
    df = pd.read_excel(file)
    df["periode"] = pd.to_datetime(df["periode"])
    df = df[df["periode"] >= MULAI]
    return df.sort_values(["provinsi", "periode"]).reset_index(drop=True)


def daftar_seri_layak(df):
    """Pasangan (provinsi, kategori) yang terisi penuh 83 bulan."""
    jumlah = df.groupby("provinsi")[KOLOM_NTP].count()
    return [(p, k) for p in jumlah.index for k in KOLOM_NTP
            if jumlah.loc[p, k] == BULAN_PENUH]


def ambil_seri(df, provinsi, kolom, bagian="full"):
    """bagian: 'train' (<= CUTOFF), 'test' (> CUTOFF), atau 'full'."""
    s = df.loc[df["provinsi"] == provinsi].set_index("periode")[kolom].dropna()
    if bagian == "train":
        s = s[s.index <= CUTOFF]
    elif bagian == "test":
        s = s[s.index > CUTOFF]
    return s.asfreq("MS")


# ================================================================== stasioneritas
def uji_stasioner(x):
    x = pd.Series(x).dropna().astype(float)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")            # InterpolationWarning KPSS
        adf_p = adfuller(x, autolag="AIC")[1]
        kpss_p = kpss(x, regression="c", nlags="auto")[1]
    return {"adf_p": adf_p, "kpss_p": kpss_p,
            "stasioner": (adf_p < ALPHA) and (kpss_p >= ALPHA)}


def tentukan_d(train, max_d=2):
    """d terkecil yang membuat seri stasioner menurut ADF dan KPSS sekaligus."""
    x = train.copy()
    for d in range(max_d + 1):
        if uji_stasioner(x)["stasioner"]:
            return d
        x = x.diff().dropna()
    return max_d


# ================================================================== model
def _trend(d):
    # d=0 -> konstanta; d=1 -> drift; d>=2 -> tanpa tren (hindari tren kuadratik)
    return {0: "c", 1: "t"}.get(d, "n")


def fit_arima(series, order, model="ARIMA"):
    """model: 'ARIMA' (non-musiman) atau 'SARIMA' (orde p,d,q sama + komponen MUSIMAN).
    Keduanya memakai kelas ARIMA yang sama sehingga definisi tren identik (drift bila d=1)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return ARIMA(series, order=tuple(int(v) for v in order),
                     seasonal_order=MODEL[model], trend=_trend(int(order[1]))).fit()


def pilih_orde(train, d):
    """Grid p,q dengan d tetap; pilih AIC terkecil. Mengembalikan (order, tabel)."""
    rows = []
    for p, q in itertools.product(range(MAX_P + 1), range(MAX_Q + 1)):
        try:
            f = fit_arima(train, (p, d, q))
            rows.append({"order": (p, d, q), "AIC": f.aic, "BIC": f.bic})
        except Exception:
            continue
    tabel = pd.DataFrame(rows).sort_values("AIC").reset_index(drop=True)
    return tabel.loc[0, "order"], tabel


def residual(fit):
    """Residual tanpa d observasi pertama (residual awal model ber-differencing tidak bermakna)."""
    d = fit.model.order[1]
    return pd.Series(fit.resid).iloc[d:]


def ljung_box(fit, lags=(12,)):
    p, _, q = fit.model.order
    P, _, Q, _ = fit.model.seasonal_order
    return acorr_ljungbox(residual(fit), lags=list(lags), model_df=p + q + P + Q, return_df=True)


# ================================================================== evaluasi
def metrik(aktual, prediksi):
    a = np.asarray(aktual, float)
    f = np.asarray(prediksi, float)
    e = a - f
    return {"MAE": np.mean(np.abs(e)),
            "RMSE": np.sqrt(np.mean(e ** 2)),
            "MAPE": np.mean(np.abs(e / a)) * 100}


def rolling_origin(full, order, n_test=12, h=1, model="ARIMA"):
    """
    Evaluasi rolling-origin di periode uji dengan orde TETAP (dipilih di data latih).
    Titik asal digeser 1 bulan; data latih bertambah (expanding window), parameter di-fit ulang.
    Mengembalikan DataFrame aktual vs prediksi h-langkah.
    """
    rows = []
    n = len(full)
    for i in range(n - n_test, n - h + 1):
        latih = full.iloc[:i]
        f = fit_arima(latih, order, model)
        pred = f.forecast(steps=h).iloc[-1]
        rows.append({"periode": full.index[i + h - 1],
                     "aktual": full.iloc[i + h - 1], "prediksi": pred,
                     "naive": latih.iloc[-1]})
    return pd.DataFrame(rows)


def evaluasi_seri(df, provinsi, kolom, model="ARIMA", order=None, rolling=True):
    """Pipeline lengkap 1 seri: d -> orde -> fit latih -> uji hold-out -> rolling-origin.
    order=None: d dan (p,q) dipilih dari data latih. Untuk SARIMA, isi order dengan orde ARIMA terpilih."""
    train = ambil_seri(df, provinsi, kolom, "train")
    test = ambil_seri(df, provinsi, kolom, "test")
    full = ambil_seri(df, provinsi, kolom, "full")

    if order is None:
        d = tentukan_d(train)
        order, _ = pilih_orde(train, d)
    order = tuple(int(v) for v in order)
    fit = fit_arima(train, order, model)
    pred = fit.forecast(steps=len(test))
    naive = np.repeat(train.iloc[-1], len(test))

    m_mod = metrik(test, pred)
    m_naive = metrik(test, naive)
    hasil = {"provinsi": provinsi, "kategori": kolom, "model": model,
             "p": order[0], "d": order[1], "q": order[2],
             "AIC": fit.aic, "LB_p12": ljung_box(fit)["lb_pvalue"].iloc[0],
             **{f"{k}_model": v for k, v in m_mod.items()},
             **{f"{k}_naive": v for k, v in m_naive.items()}}
    if rolling:
        ro = rolling_origin(full, order, n_test=len(test), model=model)
        hasil["MAPE_ro_model"] = metrik(ro["aktual"], ro["prediksi"])["MAPE"]
        hasil["MAPE_ro_naive"] = metrik(ro["aktual"], ro["naive"])["MAPE"]
    hasil["lebih_baik_dari_naive"] = m_mod["MAPE"] < m_naive["MAPE"]
    return hasil


# ================================================================== forecast ke depan
def forecast_ke_depan(df, provinsi, kolom, order, h=12, alpha=ALPHA, model="ARIMA"):
    """Refit orde yang sama pada SELURUH data, lalu ramal h bulan setelah Nov 2026."""
    full = ambil_seri(df, provinsi, kolom, "full")
    fit = fit_arima(full, order, model)
    fc = fit.get_forecast(steps=h)
    ci = fc.conf_int(alpha=alpha)
    return pd.DataFrame({"periode": fc.predicted_mean.index,
                         "forecast": fc.predicted_mean.values,
                         "batas_bawah": ci.iloc[:, 0].values,
                         "batas_atas": ci.iloc[:, 1].values})
