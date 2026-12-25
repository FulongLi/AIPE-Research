"""Per-row model errors and their summaries by region."""
from __future__ import annotations

import numpy as np
import pandas as pd

import models
from common import ZERO_BIAS, summarise

FIT_WINDOWS = {"M3": dict(fmin=0.0, fmax=1e9, bmin=0.0), "M4": dict(fmin=50e3, fmax=200e3, bmin=0.03)}


def sinusoidal_fits(table: pd.DataFrame, window: dict) -> dict:
    """k, a, b per temperature from sinusoidal rows with H_dc == 0 (the selection the tool documents)."""
    s = table[(table.wf == "sinusoidal") & (table.H == 0.0) & (table.f >= window["fmin"]) & (table.f <= window["fmax"])
              & (table.B >= window["bmin"])]
    fits = {}
    for T, g in s.groupby("T"):
        k, a, b, rms = models.fit_steinmetz(g.f.values, g.B.values, g.P.values)
        fits[int(T)] = {"k": k, "alpha": a, "beta": b, "rms_ln_residual": rms, "n": int(len(g)),
                        "f_range_Hz": [float(g.f.min()), float(g.f.max())], "B_range_T": [float(g.B.min()), float(g.B.max())]}
    return fits


def own_predict(d: pd.DataFrame, fits: dict) -> np.ndarray:
    out = np.full(len(d), np.nan)
    for T, p in fits.items():
        m = (d["T"] == T).values
        if m.any():
            g = d[m]
            out[m] = models.igse(p["k"], p["alpha"], p["beta"], g.f.values, g.B.values, g.wf.values, g.dp.values, g.dn.values)
    return out


def errors(grade: str, d: pd.DataFrame, fits: dict | None = None) -> pd.DataFrame:
    """Signed relative errors of every model on the rows of ``d`` (columns e_M1 ...)."""
    d = d.copy()
    p1, _ = models.tool_predict(grade, d, "steinmetz")
    p2, used = models.tool_predict(grade, d, "igse")
    d["e_M1"], d["e_M2"], d["set_M2"] = p1 / d.P.values - 1, p2 / d.P.values - 1, used
    for name, f in (fits or {}).items():
        d["e_" + name] = own_predict(d, f) / d.P.values - 1
    return d


def model_columns(d: pd.DataFrame) -> list[str]:
    return [c for c in d.columns if c.startswith("e_")]


def region_table(d: pd.DataFrame, by: list[str], stage: str, grade: str) -> pd.DataFrame:
    rows = []
    for key, g in d.groupby(by, observed=True):
        key = key if isinstance(key, tuple) else (key,)
        for col in model_columns(d):
            rows.append({"material": grade, "stage": stage, "model": col[2:], **dict(zip(by, key)), **summarise(g[col])})
    return pd.DataFrame(rows)


def maps(d: pd.DataFrame, stage: str, grade: str) -> dict[str, pd.DataFrame]:
    """The summaries that make the error map. Zero bias means |H_dc| <= 2 A/m."""
    z = d[d.H.abs() <= ZERO_BIAS]
    return {
        "by_waveform_T": region_table(z, ["wclass", "T"], stage, grade),
        "by_waveform_f_B_T": region_table(z, ["wclass", "fband", "Bband", "T"], stage, grade),
        "by_bias": region_table(d[d.dab], ["wclass", "Bband", "T", "Hband"], stage, grade),
    }


# ---- DC-bias correction (fixed on development rows; see PREREGISTRATION.md, Deviations) -------------

H_REF, T_REF, T_SPAN = 30.0, 25.0, 65.0


def bias_factor(H, T, c: float, s: float):
    """F = 1 + c (1 - s ((T - 25)/65)^2) (H/30)^2 ; two free parameters per material, c and s."""
    return 1.0 + c * (1.0 - s * ((np.asarray(T, float) - T_REF) / T_SPAN) ** 2) * (np.asarray(H, float) / H_REF) ** 2


def fit_bias(ratio, H, T) -> dict:
    """Least squares on ln(measured / iGSE) - ln F over the rows given (development rows)."""
    from scipy.optimize import least_squares
    y = np.log(np.asarray(ratio, float))
    # the zero-bias offset of iGSE is not the correction's business: remove the per-temperature zero-bias median first
    off = np.zeros(len(y))
    Tv, Hv = np.asarray(T), np.asarray(H, float)
    for t in np.unique(Tv):
        m = Tv == t
        off[m] = np.median(y[m & (np.abs(Hv) <= ZERO_BIAS)])
    res = least_squares(lambda p: y - off - np.log(np.clip(bias_factor(Hv, Tv, p[0], p[1]), 1e-6, None)), x0=[0.8, 0.5])
    return {"c": float(res.x[0]), "s": float(res.x[1]), "n": int(len(y)), "rms_ln_residual": float(np.sqrt(np.mean(res.fun ** 2))),
            "form": "F = 1 + c (1 - s ((T_degC - 25)/65)^2) (H_dc/30 A/m)^2"}


def refit_igse(d: pd.DataFrame) -> dict:
    """Baseline with the same rows: k, a, b per temperature by least squares in log space on every row of ``d``
    (iGSE is linear in ln k and ln B, not in alpha, so alpha is found by a bounded scalar search)."""
    from scipy.optimize import minimize_scalar
    out = {}
    for T, g in d.groupby("T"):
        f, B, P = g.f.values, g.B.values, g.P.values
        sinus = (g.wf == "sinusoidal").values

        def solve(a):
            # ln P = ln k + a ln f + b ln B + ln S(a, b); S depends weakly on b through k_i: iterate b
            b = 2.5
            for _ in range(30):
                shape = np.where(sinus, 1.0, models.igse_ki(1.0, a, b) * 2.0 ** b * models.shape_factor(a, g.wf.values, g.dp.fillna(0.5).values, g.dn.fillna(0.5).values))
                y = np.log(P) - a * np.log(f) - np.log(shape)
                A = np.column_stack([np.ones(len(y)), np.log(B)])
                coef, *_ = np.linalg.lstsq(A, y, rcond=None)
                if abs(coef[1] - b) < 1e-9:
                    break
                b = float(coef[1])
            res = y - A @ coef
            return float(np.sum(res ** 2)), float(np.exp(coef[0])), b

        best = minimize_scalar(lambda a: solve(a)[0], bounds=(1.0, 2.5), method="bounded", options={"xatol": 1e-6})
        sse, k, b = solve(best.x)
        out[int(T)] = {"k": k, "alpha": float(best.x), "beta": b, "rms_ln_residual": float(np.sqrt(sse / len(g))), "n": int(len(g))}
    return out
