"""Core-loss models: own Steinmetz / iGSE implementation and the design tool's evaluator."""
from __future__ import annotations

from functools import lru_cache

import numpy as np
from scipy import integrate


@lru_cache(maxsize=None)
def igse_ki(k: float, a: float, b: float) -> float:
    """iGSE coefficient k_i such that iGSE equals k f^a B^b for a sinusoid (own quadrature)."""
    val, _ = integrate.quad(lambda th: abs(np.cos(th)) ** a, 0.0, 2.0 * np.pi, limit=200)
    return k / ((2.0 * np.pi) ** (a - 1.0) * val * 2.0 ** (b - a))


def shape_factor(a: float, wf, dp, dn):
    """Sum over the sloped segments of x_i^(1-a); each segment spans the full peak-to-peak swing.

    triangular: rise dp, fall 1-dp. trapezoidal: rise dp, fall dn, flat in between (no contribution).
    """
    dp = np.asarray(dp, float)
    dn = np.asarray(dn, float)
    fall = np.where(np.asarray(wf) == "triangular", 1.0 - dp, dn)
    return dp ** (1.0 - a) + fall ** (1.0 - a)


def steinmetz(k, a, b, f, B):
    return k * np.asarray(f, float) ** a * np.asarray(B, float) ** b


def igse(k, a, b, f, B, wf, dp, dn):
    """Own iGSE for the table's waveform classes (sinusoidal rows: Steinmetz, to which iGSE reduces)."""
    f = np.asarray(f, float)
    B = np.asarray(B, float)
    wf = np.asarray(wf)
    out = steinmetz(k, a, b, f, B)
    m = wf != "sinusoidal"
    if m.any():
        out[m] = igse_ki(k, a, b) * (2.0 * B[m]) ** b * f[m] ** a * shape_factor(a, wf[m], np.asarray(dp)[m], np.asarray(dn)[m])
    return out


def fit_steinmetz(f, B, P):
    """Ordinary least squares in log space; returns k, a, b and the RMS residual of ln P."""
    A = np.column_stack([np.ones(len(f)), np.log(f), np.log(B)])
    coef, *_ = np.linalg.lstsq(A, np.log(P), rcond=None)
    res = np.log(P) - A @ coef
    return float(np.exp(coef[0])), float(coef[1]), float(coef[2]), float(np.sqrt(np.mean(res ** 2)))


# ---- the design tool (AIPE Magnetics Design) -------------------------------------------------------

def tool_evaluator(grade: str):
    from aipe_magnetics_design.data_access import LossEvaluator
    return LossEvaluator.for_material(grade)


def tool_shape(wf: str, dp: float, dn: float):
    from aipe_magnetics_design.data_access import FluxShape
    if wf == "sinusoidal":
        return FluxShape.sinusoid()
    if wf == "triangular":
        return FluxShape.triangular(float(dp))
    flat = (1.0 - dp - dn) / 2.0
    pts = [(0.0, -1.0), (dp, 1.0), (dp + flat, 1.0), (dp + flat + dn, -1.0), (1.0, -1.0)]
    return FluxShape.piecewise_linear(pts)


def tool_predict(grade: str, d, model: str):
    """Shipped-parameter prediction for every row of ``d`` through the tool's LossEvaluator.

    model 'steinmetz': waveform ignored (the tool's sinusoidal path); 'igse': the row's waveform.
    Returns the predictions and the id of the parameter set the tool selected for each row.
    """
    ev = tool_evaluator(grade)
    out = np.full(len(d), np.nan)
    used = np.empty(len(d), dtype=object)
    keys = d[["f", "T_K", "wf", "dp", "dn"]].copy()
    if model == "steinmetz":
        keys["wf"], keys["dp"], keys["dn"] = "sinusoidal", np.nan, np.nan
    keys["dp"] = keys["dp"].fillna(-1.0)
    keys["dn"] = keys["dn"].fillna(-1.0)
    B = d.B.values
    for (f, t, wf, dp, dn), idx in keys.groupby(["f", "T_K", "wf", "dp", "dn"]).indices.items():
        r = ev.loss_density(float(f), B[idx], float(t), tool_shape(wf, dp, dn), policy="warn")
        out[idx] = r.loss_density
        used[idx] = "+".join(r.sets)
    return out, used
