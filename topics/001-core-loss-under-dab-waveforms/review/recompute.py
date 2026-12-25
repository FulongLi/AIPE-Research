#!/usr/bin/env python
"""Independent recomputation of the headline numbers of topic 001 (checker).

Run:  python review/recompute.py --record <magnetics-design-result.json> [--scratch DIR]
      (or --skip-design to leave out C8)

Does not import, read or run anything from the topic's src/, results/ or
figures/. Inputs: the measurement tables exported through the database CLI,
the design tool's shipped Steinmetz sets and core data, and (part C8) the
design tool's public API.  Output: review/recomputed.json and a text log on
stdout.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import integrate, interpolate, optimize, special

HERE = Path(__file__).resolve().parent
TEMPS = [25, 50, 70, 90]
MATERIALS = ["n87", "3c90", "3c94", "3e6", "3f4", "77", "78", "n27", "n30", "n49"]
OUT: dict = {}


def log(*a):
    print(*a, flush=True)


# --------------------------------------------------------------------------
# data
# --------------------------------------------------------------------------
def export_table(mat: str, scratch: Path) -> Path:
    path = scratch / "data" / f"{mat}.csv"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        exe = Path(sys.executable).parent / "aipe-magnetics-db"
        subprocess.run(
            [str(exe), "measurements", "table",
             f"measurement.princeton-magnet-{mat}-core-loss", "--csv", str(path)],
            check=True, stdout=subprocess.DEVNULL)
    return path


def load(mat: str, scratch: Path) -> pd.DataFrame:
    d = pd.read_csv(export_table(mat, scratch))
    d.columns = ["f", "B", "H", "dp", "dn", "w", "T", "P"]
    d["Tc"] = (d["T"] - 273.15).round().astype(int)
    d["held"] = (d.f >= 85e3) & (d.f <= 120e3)
    d["zero"] = d.H.abs() <= 2.0
    d["tri50"] = (d.w == "triangular") & ((d.dp - 0.5).abs() <= 0.05 + 1e-12)
    d["dwell"] = 1.0 - d.dp - d.dn
    d["sym"] = (d.w == "trapezoidal") & ((d.dp - d.dn).abs() <= 0.05 + 1e-12)
    return d


def shipped_sets(material: str) -> dict:
    from aipe_magnetics_design.data_access import material_data
    md = material_data(material.upper())
    out = {}
    for s in md.steinmetz_sets:
        out[s.id] = (float(s.k.magnitude("W/m^3")), float(s.alpha), float(s.beta))
    return out


# --------------------------------------------------------------------------
# iGSE, own implementation (closed form of the angular integral by the
# beta function, not by quadrature)
# --------------------------------------------------------------------------
def cos_integral(alpha):
    """integral_0^2pi |cos t|^alpha dt = 2 sqrt(pi) Gamma((a+1)/2)/Gamma(a/2+1)."""
    return 2.0 * math.sqrt(math.pi) * np.exp(
        special.gammaln((alpha + 1) / 2) - special.gammaln(alpha / 2 + 1))


def k_i(k, alpha, beta):
    return k / ((2 * math.pi) ** (alpha - 1) * cos_integral(alpha) * 2.0 ** (beta - alpha))


def igse_rows(d: pd.DataFrame, k, alpha, beta) -> np.ndarray:
    """Loss density for table rows of one temperature (k, alpha, beta scalars)."""
    f = d.f.to_numpy()
    B = d.B.to_numpy()
    sin = (d.w == "sinusoidal").to_numpy()
    dp = np.where(sin, 0.5, d.dp.to_numpy())
    dn = np.where(sin, 0.5, d.dn.to_numpy())
    shape = dp ** (1 - alpha) + dn ** (1 - alpha)
    p = k_i(k, alpha, beta) * (2 * B) ** beta * f ** alpha * shape
    return np.where(sin, k * f ** alpha * B ** beta, p)


def igse_general(f, tb, k, alpha, beta):
    """iGSE for an arbitrary piecewise-linear period, tb = [(t/T, B), ...]
    closed (last point = first point one period later); minor loops ignored."""
    t = np.array([x[0] for x in tb], float)
    b = np.array([x[1] for x in tb], float)
    dt = np.diff(t) / f
    db = np.diff(b)
    dbpp = b.max() - b.min()
    m = dt > 0
    return k_i(k, alpha, beta) * dbpp ** (beta - alpha) * f * np.sum(
        np.abs(db[m] / dt[m]) ** alpha * dt[m])


def m2(d: pd.DataFrame, sets: dict, mat: str) -> np.ndarray:
    p = np.full(len(d), np.nan)
    for T in TEMPS:
        sid = f"set.magnet-fit-{mat}-{T}c"
        if sid not in sets:
            continue
        m = (d.Tc == T).to_numpy()
        p[m] = igse_rows(d[m], *sets[sid])
    return p


def med(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return (float(np.median(x)) if len(x) else float("nan")), int(len(x))


def pct(x):
    return f"{100 * x:+.1f}"


# --------------------------------------------------------------------------
# iv. sanity of the iGSE implementation
# --------------------------------------------------------------------------
def sanity():
    log("\n== (iv) sanity of own iGSE ==")
    res = {}
    # quadrature check of the closed-form angular integral
    for a in (1.0, 1.3452, 2.0):
        q = integrate.quad(lambda t: abs(math.cos(t)) ** a, 0, 2 * math.pi, limit=200)[0]
        res[f"cos_integral_alpha_{a}"] = [cos_integral(a), q]
    # (1) finely sampled sinusoid through the general piecewise-linear routine
    k, a, b = 12.821928181918144, 1.3452409107313201, 2.5748590090007264
    n = 20000
    tt = np.linspace(0, 1, n + 1)
    p_sin = igse_general(1e5, list(zip(tt, 0.1 * np.sin(2 * np.pi * tt))), k, a, b)
    res["sinusoid_igse_over_steinmetz"] = p_sin / (k * 1e5 ** a * 0.1 ** b)
    # (2) 50 % triangle against closed forms: alpha = 2 -> 8/pi^2 (the ratio of
    # mean squared dB/dt of a triangle and a sinusoid of equal amplitude),
    # alpha = 1 -> exactly 1
    for a2, expect in ((2.0, 8 / math.pi ** 2), (1.0, 1.0)):
        tri = igse_general(1e5, [(0, -0.1), (0.5, 0.1), (1, -0.1)], 1.0, a2, 2.5)
        res[f"triangle_over_sine_alpha_{a2}"] = [tri / (1e5 ** a2 * 0.1 ** 2.5), expect]
    # (3) row formula against the general routine for an asymmetric trapezoid
    row = pd.DataFrame({"f": [1e5], "B": [0.1], "dp": [0.2], "dn": [0.4], "w": ["trapezoidal"]})
    g = igse_general(1e5, [(0, -0.1), (0.2, 0.1), (0.4, 0.1), (0.8, -0.1), (1.0, -0.1)], k, a, b)
    res["row_formula_over_general_trapezoid"] = float(igse_rows(row, k, a, b)[0] / g)
    for kk, v in res.items():
        log(f"  {kk}: {v}")
    OUT["sanity"] = res


def tool_m2(d: pd.DataFrame):
    """M2 as the design tool's evaluator returns it, for every N87 row
    (the tool chooses the parameter set itself)."""
    from aipe_magnetics_design.data_access import LossEvaluator, FluxShape
    ev = LossEvaluator.for_material("N87")
    shapes = {}
    out = np.empty(len(d))
    used = []
    for i, r in enumerate(d.itertuples(index=False)):
        key = (r.w, r.dp, r.dn)
        if key not in shapes:
            if r.w == "sinusoidal":
                shapes[key] = FluxShape.sinusoid()
            elif r.w == "triangular":
                shapes[key] = FluxShape.piecewise_linear([(0.0, -1.0), (r.dp, 1.0), (1.0, -1.0)])
            else:
                fl = (1 - r.dp - r.dn) / 2
                shapes[key] = FluxShape.piecewise_linear(
                    [(0.0, -1.0), (r.dp, 1.0), (r.dp + fl, 1.0), (r.dp + fl + r.dn, -1.0), (1.0, -1.0)])
        res = ev.loss_density(float(r.f), float(r.B), float(r.T), shapes[key], policy="warn")
        p = res.loss_density
        out[i] = float(p.magnitude("W/m^3")) if hasattr(p, "magnitude") else float(p)
        used.append("+".join(res.sets))
    return out, np.array(used)


def tool_crosscheck(d: pd.DataFrame):
    """Own M2 (shipped set of the row's temperature) against the tool's evaluator on all rows."""
    pt, used = tool_m2(d)
    rel = d.p2.to_numpy() / pt - 1
    bad = np.abs(rel) > 1e-9
    own_set = np.array([f"set.magnet-fit-n87-{t}c" for t in d.Tc])
    other = used != own_set
    res = dict(rows=len(d), rows_differing=int(bad.sum()), rows_differing_held_out=int((bad & d.held.to_numpy()).sum()),
               rows_tool_used_other_set=int(other.sum()),
               max_rel_diff_same_set=float(np.abs(rel[~other]).max()),
               rel_range_other_set=[float(rel[other].min()), float(rel[other].max())] if other.any() else None,
               other_sets={})
    log(f"\n== own M2 against the tool's evaluator, all {len(d)} rows ==")
    log(f"  rows where the tool used the set of the row's temperature: max |ratio-1| = {res['max_rel_diff_same_set']:.1e}")
    log(f"  rows where the tool used another set: {res['rows_tool_used_other_set']} "
        f"(held-out: {int((other & d.held.to_numpy()).sum())}); own/tool - 1 from {rel[other].min():+.3f} to {rel[other].max():+.3f}")
    dd = d[other].assign(used=used[other])
    for (T, u), g in dd.groupby(["Tc", "used"]):
        res["other_sets"][f"{T} degC -> {u}"] = dict(n=len(g), f_min=float(g.f.min()), f_max=float(g.f.max()),
                                                    B_min=float(g.B.min()), B_max=float(g.B.max()))
        log(f"    {T} degC rows evaluated with {u}: n={len(g)}, f {g.f.min():.0f}..{g.f.max():.0f} Hz, B {g.B.min():.4f}..{g.B.max():.4f} T")
    OUT["m2_own_vs_tool"] = res
    return pt


# --------------------------------------------------------------------------
# C1
# --------------------------------------------------------------------------
def c1(d, sets):
    log("\n== C1: OLS fit to sinusoidal rows with H_dc == 0 ==")
    res = {}
    for T in TEMPS:
        s = d[(d.w == "sinusoidal") & (d.H == 0.0) & (d.Tc == T)]
        x1, x2, y = np.log(s.f.to_numpy()), np.log(s.B.to_numpy()), np.log(s.P.to_numpy())
        # normal equations on centred variables (route differs from a lstsq call)
        X = np.column_stack([x1 - x1.mean(), x2 - x2.mean()])
        ab = np.linalg.solve(X.T @ X, X.T @ (y - y.mean()))
        lnk = y.mean() - ab[0] * x1.mean() - ab[1] * x2.mean()
        k, a, b = sets[f"set.magnet-fit-n87-{T}c"]
        # same fit with |H| <= 2 for the ambiguity note
        s2 = d[(d.w == "sinusoidal") & d.zero & (d.Tc == T)]
        A2 = np.column_stack([np.ones(len(s2)), np.log(s2.f), np.log(s2.B)])
        c2 = np.linalg.lstsq(A2, np.log(s2.P.to_numpy()), rcond=None)[0]
        res[T] = dict(n=len(s), k=float(np.exp(lnk)), alpha=float(ab[0]), beta=float(ab[1]),
                      shipped=[k, a, b], d_alpha=float(ab[0] - a), d_beta=float(ab[1] - b),
                      k_rel=float(np.exp(lnk) / k - 1),
                      n_abs2=len(s2), d_alpha_abs2=float(c2[1] - a), d_beta_abs2=float(c2[2] - b))
        log(f"  {T} degC n={len(s)}: k={np.exp(lnk):.6g} alpha={ab[0]:.8f} beta={ab[1]:.8f} | "
            f"d_alpha={ab[0]-a:+.2e} d_beta={ab[1]-b:+.2e} k_rel={np.exp(lnk)/k-1:+.2e} | "
            f"|H|<=2: n={len(s2)} d_alpha={c2[1]-a:+.2e} d_beta={c2[2]-b:+.2e}")
    OUT["C1"] = res


# --------------------------------------------------------------------------
# C2, C3, C4, C9
# --------------------------------------------------------------------------
def c2(d):
    log("\n== C2: held-out design box, triangular 50 %, zero bias ==")
    res = {}
    box = d.held & (d.B >= 0.10) & (d.B <= 0.20) & d.tri50 & d.zero
    for T in TEMPS:
        e = d.e[box & (d.Tc == T)]
        m, n = med(e)
        res[T] = dict(median_e=m, n=n, median_abs_e=med(e.abs())[0], mean_e=float(e.mean()),
                      n_exact_zero=int((box & (d.Tc == T) & (d.H == 0)).sum()),
                      n_duty_exact=int((box & (d.Tc == T) & (d.dp == 0.5)).sum()))
        log(f"  {T} degC: median e {pct(m)} % n={n} median|e| {100*res[T]['median_abs_e']:.1f} % "
            f"mean e {pct(res[T]['mean_e'])} % (H==0: {res[T]['n_exact_zero']}, dp==0.5: {res[T]['n_duty_exact']})")
    OUT["C2"] = res


def wave_masks(d):
    return {
        "triangular 50 %": d.tri50,
        "dwell 0.2": d.sym & ((d.dwell - 0.2).abs() <= 0.05 + 1e-12),
        "dwell 0.4": d.sym & ((d.dwell - 0.4).abs() <= 0.05 + 1e-12),
        "dwell 0.6": d.sym & ((d.dwell - 0.6).abs() <= 0.05 + 1e-12),
        "dwell 0.8": d.sym & ((d.dwell - 0.8).abs() <= 0.05 + 1e-12),
        "sinusoidal": d.w == "sinusoidal",
    }


def c3(d):
    log("\n== C3: zero bias, all amplitudes, median e by waveform ==")
    res = {}
    for part, pm in (("held-out", d.held), ("development", ~d.held)):
        for name, wm in wave_masks(d).items():
            row = {}
            for T in TEMPS:
                e = d.e[pm & wm & d.zero & (d.Tc == T)]
                m, n = med(e)
                row[T] = dict(median_e=m, n=n, mean_e=float(e.mean()) if n else float("nan"))
            res[f"{part} | {name}"] = row
            log(f"  {part:12s} {name:16s} " + " ".join(f"{pct(row[T]['median_e'])}({row[T]['n']})" for T in TEMPS))
    OUT["C3"] = res


def bias_level(H):
    a = np.abs(H)
    out = np.full(len(a), -1)
    out[a <= 2] = 0
    out[(a > 2) & (a <= 22.5)] = 15
    out[(a > 22.5) & (a <= 37.5)] = 30
    out[(a > 37.5) & (a <= 52.5)] = 45
    out[(a > 52.5)] = 60
    return out


def c4(d):
    log("\n== C4: DC bias, held-out, triangular 50 %, 0.03 < B <= 0.1 T ==")
    res = {}
    sel = d.held & d.tri50 & (d.B > 0.03) & (d.B <= 0.1)
    lev = bias_level(d.H.to_numpy())
    for L in (0, 15, 30, 45, 60):
        row = {}
        for T in TEMPS:
            m, n = med(d.e[sel & (lev == L) & (d.Tc == T)])
            row[T] = dict(median_e=m, n=n)
        res[L] = row
        log(f"  {L:2d} A/m: " + " ".join(f"{pct(row[T]['median_e'])}({row[T]['n']})" for T in TEMPS))
    OUT["C4"] = res


def c9(scratch):
    log("\n== C9: other materials, held-out, zero bias, triangular 50 % ==")
    res = {}
    for mat in MATERIALS[1:]:
        try:
            sets = shipped_sets(mat)
        except Exception as exc:
            log(f"  {mat}: no material data ({type(exc).__name__})")
            continue
        d = load(mat, scratch)
        d["e"] = m2(d, sets, mat) / d.P - 1
        row = {}
        for T in TEMPS:
            m, n = med(d.e[d.held & d.zero & d.tri50 & (d.Tc == T)])
            row[T] = dict(median_e=m, n=n)
        res[mat] = row
        log(f"  {mat:5s} " + " ".join(f"{pct(row[T]['median_e'])}({row[T]['n']})" for T in TEMPS))
    OUT["C9"] = res


# --------------------------------------------------------------------------
# C5: measured loss at the design point by two interpolations that differ
# from the builder's local plane fit
# --------------------------------------------------------------------------
F0, B0 = 1.0e5, 0.1464


def interp_perfreq(s: pd.DataFrame, f0=F0, b0=B0, window=1.6, deg=2):
    """Route A: group rows by nominal frequency (nearest kHz); in each group fit
    a polynomial of degree `deg` in ln B to ln P over rows within a factor
    `window` of b0; evaluate at b0; then interpolate ln P linearly in ln f
    between the groups that bracket f0.  Returns (value, rms residual, info)."""
    s = s[(s.B >= b0 / window) & (s.B <= b0 * window)]
    grp = (s.f / 1e3).round().astype(int)
    pts = []
    for g, r in s.groupby(grp):
        if len(r) < deg + 2 or r.B.min() > b0 or r.B.max() < b0:
            continue
        c = np.polyfit(np.log(r.B / b0), np.log(r.P), deg)
        rms = float(np.sqrt(np.mean((np.polyval(c, np.log(r.B / b0)) - np.log(r.P)) ** 2)))
        pts.append((float(r.f.mean()), float(c[-1]), rms, len(r)))
    if not pts:
        return float("nan"), float("nan"), "not covered"
    pts.sort()
    fs = np.array([p[0] for p in pts])
    if fs.min() > f0 * 1.0005 or fs.max() < f0 / 1.0005:
        return float("nan"), float("nan"), "f not bracketed"
    lo = pts[int(np.searchsorted(fs, f0, side="right")) - 1] if fs.min() <= f0 else pts[0]
    hi_candidates = [p for p in pts if p[0] > lo[0]]
    if not hi_candidates:
        lo, hi = pts[-2], pts[-1]
    else:
        hi = hi_candidates[0]
    w = (math.log(f0) - math.log(lo[0])) / (math.log(hi[0]) - math.log(lo[0]))
    val = math.exp(lo[1] + w * (hi[1] - lo[1]))
    return val, max(lo[2], hi[2]), f"groups {lo[0]:.0f} Hz (n={lo[3]}), {hi[0]:.0f} Hz (n={hi[3]})"


def interp_griddata(s: pd.DataFrame, f0=F0, b0=B0):
    """Route B: piecewise-linear (Delaunay) interpolation of ln P over (ln f, ln B)."""
    s = s[(s.f > f0 / 1.5) & (s.f < f0 * 1.5) & (s.B > b0 / 2) & (s.B < b0 * 2)]
    if len(s) < 4:
        return float("nan")
    pts = np.column_stack([np.log(s.f / f0) * 1.0, np.log(s.B / b0)])
    try:
        v = interpolate.griddata(pts, np.log(s.P.to_numpy()), [(0.0, 0.0)], method="linear")[0]
    except Exception:
        return float("nan")
    return float(np.exp(v))


def interp_plane(s: pd.DataFrame, f0=F0, b0=B0):
    """Diagnostic only: the local log-log plane fit as the claim describes the
    builder's method (rows within a factor 1.3 in f and 1.25 in B), written
    from that description after routes A and B were final, to locate the
    source of a difference.  Returns (value, rms, mean residual of the fit
    minus the measurement over the rows of the nominal frequency nearest f0)."""
    s = s[(s.f >= f0 / 1.3) & (s.f <= f0 * 1.3) & (s.B >= b0 / 1.25) & (s.B <= b0 * 1.25)]
    if len(s) < 8 or s.B.min() > b0 or s.B.max() < b0 or s.f.min() > f0 or s.f.max() < f0:
        return float("nan"), float("nan"), float("nan")
    A = np.column_stack([np.ones(len(s)), np.log(s.f / f0), np.log(s.B / b0)])
    y = np.log(s.P.to_numpy())
    c = np.linalg.lstsq(A, y, rcond=None)[0]
    r = A @ c - y
    near = (np.abs(np.log(s.f / f0)) < 0.02).to_numpy()
    return float(np.exp(c[0])), float(np.sqrt(np.mean(r ** 2))), float(r[near].mean()) if near.any() else float("nan")


def c5(d):
    log("\n== C5: measured loss density at 100 kHz, 0.1464 T ==")
    res = {}
    tri0 = d[d.tri50 & d.zero]
    tri15 = d[d.tri50 & (d.H.abs() >= 13) & (d.H.abs() <= 17)]
    tri30 = d[d.tri50 & (d.H.abs() >= 28) & (d.H.abs() <= 32)]
    tz = d[d.sym & ((d.dwell - 0.2).abs() <= 0.05 + 1e-12) & d.zero]
    for T in TEMPS:
        r = {}
        for name, s in (("tri0", tri0), ("tri15", tri15), ("tri30", tri30), ("trap02", tz)):
            st = s[s.Tc == T]
            a, rms, info = interp_perfreq(st)
            a1 = interp_perfreq(st, deg=1, window=1.3)[0]
            b = interp_griddata(st)
            near = st[(st.f > 95e3) & (st.f < 105e3)]
            r[name] = dict(perfreq_quadratic=a, perfreq_rms=rms, perfreq_linear_narrow=a1, griddata=b,
                           info=info, bmax_100k=float(near.B.max()) if len(near) else None, n_100k=len(near))
        pl = interp_plane(tri0[tri0.Tc == T])
        r["diagnostic_plane_fit"] = dict(value=pl[0], rms=pl[1], mean_residual_at_100kHz_rows=pl[2],
                                         trap02=interp_plane(tz[tz.Tc == T])[0],
                                         ratio15=interp_plane(tri15[tri15.Tc == T])[0] / pl[0])
        r["ratio15"] = dict(perfreq=r["tri15"]["perfreq_quadratic"] / r["tri0"]["perfreq_quadratic"],
                            griddata=r["tri15"]["griddata"] / r["tri0"]["griddata"])
        res[T] = r
        log(f"  {T} degC tri zero bias: A {r['tri0']['perfreq_quadratic']/1e3:.1f}  A' {r['tri0']['perfreq_linear_narrow']/1e3:.1f}"
            f"  B {r['tri0']['griddata']/1e3:.1f} kW/m^3 (rms {100*r['tri0']['perfreq_rms']:.1f} %; {r['tri0']['info']})")
        log(f"           15 A/m ratio: A {r['ratio15']['perfreq']:.3f} B {r['ratio15']['griddata']:.3f}; "
            f"30 A/m: A {r['tri30']['perfreq_quadratic']} B {r['tri30']['griddata']} (max B near 100 kHz {r['tri30']['bmax_100k']})")
        log(f"           trapezoid dwell 0.2: A {r['trap02']['perfreq_quadratic']/1e3:.1f} A' {r['trap02']['perfreq_linear_narrow']/1e3:.1f}"
            f" B {r['trap02']['griddata']/1e3:.1f} kW/m^3")
        dg = r["diagnostic_plane_fit"]
        log(f"           diagnostic plane fit (builder's described method): {dg['value']/1e3:.1f} kW/m^3, rms {100*dg['rms']:.1f} %, "
            f"mean (fit - measured) over the 100 kHz rows {100*dg['mean_residual_at_100kHz_rows']:+.1f} %; "
            f"trapezoid {dg['trap02']/1e3:.1f}; 15 A/m ratio {dg['ratio15']:.3f}")
    OUT["C5"] = res
    return res


# --------------------------------------------------------------------------
# C6
# --------------------------------------------------------------------------
def c6(sets, c5res):
    log("\n== C6: core loss in E 70/33/32 at the design point ==")
    from aipe_magnetics_design.data_access import core_data
    c = core_data("core.tdk-e70-33-32")

    def mag(q, unit):
        return float(q.magnitude(unit)) if hasattr(q, "magnitude") else float(q)
    Ve, Ae = mag(c.effective_volume, "m^3"), mag(c.effective_area, "m^2")
    b = 800.0 / (4 * F0 * 20 * Ae)
    row = pd.DataFrame({"f": [F0], "B": [B0], "dp": [0.5], "dn": [0.5], "w": ["triangular"]})
    res = dict(Ve=Ve, Ae=Ae, B_20_turns=b)
    for T in (25, 90):
        p = float(igse_rows(row, *sets[f"set.magnet-fit-n87-{T}c"])[0])
        meas = c5res[T]["tri0"]["perfreq_quadratic"]
        meas_b = c5res[T]["tri0"]["griddata"]
        res[T] = dict(model_W=p * Ve, measured_W=meas * Ve, measured_W_griddata=meas_b * Ve,
                      rel=p / meas - 1, rel_griddata=p / meas_b - 1)
        log(f"  {T} degC: iGSE {p*Ve:.2f} W, measured {meas*Ve:.2f} W (route B {meas_b*Ve:.2f} W), "
            f"rel {pct(p/meas-1)} % (route B {pct(p/meas_b-1)} %)")
    p100 = float(igse_rows(row, *sets["set.tdk-datasheet-fit-n87-100c"])[0])
    res["own_100c_W"] = p100 * Ve
    res["published_over_measured90"] = 19.14 / res[90]["measured_W"] - 1
    log(f"  B for 20 turns = {b:.4f} T; own iGSE with the 100 degC set: {p100*Ve:.2f} W; "
        f"published 19.14 W vs measured 90 degC: {pct(res['published_over_measured90'])} %")
    OUT["C6"] = res
    return Ve, Ae


# --------------------------------------------------------------------------
# C7
# --------------------------------------------------------------------------
def corr_F(c, s, Tc, H):
    return 1 + c * (1 - s * ((Tc - 25) / 65.0) ** 2) * (H / 30.0) ** 2


def c7(d, key="C7", title="C7: DC-bias correction (own M2)"):
    log(f"\n== {title} ==")
    dev = d[~d.held]
    y = np.log(dev.P / dev.p2)
    off = {T: float(np.median(y[(dev.Tc == T) & dev.zero])) for T in TEMPS}
    yy = (y - dev.Tc.map(off)).to_numpy()
    Tc, H = dev.Tc.to_numpy(), dev.H.to_numpy()

    def resid(p):
        F = corr_F(p[0], p[1], Tc, H)
        return yy - np.log(np.maximum(F, 1e-9))
    # route: derivative-free simplex on the sum of squares, then confirmed by
    # a trust-region least-squares start from another point
    nm = optimize.minimize(lambda p: float(np.sum(resid(p) ** 2)), [0.5, 0.2], method="Nelder-Mead",
                           options=dict(xatol=1e-7, fatol=1e-10, maxiter=4000))
    ls = optimize.least_squares(resid, [1.5, 0.9])
    c, s = nm.x
    log(f"  zero-bias offsets ln(meas/M2) per T: { {T: round(v, 4) for T, v in off.items()} }")
    log(f"  c = {c:.4f}, s = {s:.4f} (simplex); c = {ls.x[0]:.4f}, s = {ls.x[1]:.4f} (trust region); n dev = {len(dev)}")
    # variant: fit on biased development rows only
    mb = ~dev.zero.to_numpy()
    ls_b = optimize.least_squares(lambda p: resid(p)[mb], [1.0, 0.5])
    # variant: no offset removal
    y0 = y.to_numpy()
    ls_n = optimize.least_squares(lambda p: y0 - np.log(np.maximum(corr_F(p[0], p[1], Tc, H), 1e-9)), [1.0, 0.5])
    log(f"  variants: biased dev rows only c={ls_b.x[0]:.3f} s={ls_b.x[1]:.3f}; without offset removal c={ls_n.x[0]:.3f} s={ls_n.x[1]:.3f}")

    # baseline: iGSE with k, alpha, beta refitted per temperature on all dev rows
    base = np.full(len(d), np.nan)
    bpar = {}
    for T in TEMPS:
        dv = dev[dev.Tc == T]
        lp = np.log(dv.P.to_numpy())

        def r(p, dv=dv, lp=lp):
            return np.log(igse_rows(dv, math.exp(p[0]), p[1], p[2])) - lp
        fit = optimize.least_squares(r, [0.0, 1.5, 2.5], x_scale=[5, 0.5, 0.5])
        bpar[T] = [float(math.exp(fit.x[0])), float(fit.x[1]), float(fit.x[2])]
        m = (d.Tc == T).to_numpy()
        base[m] = igse_rows(d[m], *bpar[T])
        log(f"  baseline {T} degC: k={bpar[T][0]:.5g} alpha={bpar[T][1]:.4f} beta={bpar[T][2]:.4f} (n={len(dv)})")
    d = d.assign(pb=base)
    F = corr_F(c, s, d.Tc.to_numpy(), d.H.to_numpy())
    Foff = F * np.exp(d.Tc.map(off).to_numpy())
    e_unc = d.p2 / d.P - 1
    e_cor = d.p2 * F / d.P - 1
    e_cor_off = d.p2 * Foff / d.P - 1
    e_base = d.pb / d.P - 1
    res = dict(c=float(c), s=float(s), c_ls=float(ls.x[0]), s_ls=float(ls.x[1]), offsets=off,
               n_dev=len(dev), baseline_params=bpar,
               variant_biased_only=[float(ls_b.x[0]), float(ls_b.x[1])],
               variant_no_offset=[float(ls_n.x[0]), float(ls_n.x[1])])
    regions = {
        "held-out biased": d.held & ~d.zero,
        "held-out design box tri50 biased": d.held & ~d.zero & d.tri50 & (d.B >= 0.10) & (d.B <= 0.20),
        "held-out zero bias (outside)": d.held & d.zero,
    }
    for name, m in regions.items():
        r_ = dict(n=int(m.sum()),
                  uncorrected=float(np.median(e_unc[m].abs())),
                  corrected=float(np.median(e_cor[m].abs())),
                  corrected_with_offset=float(np.median(e_cor_off[m].abs())),
                  baseline=float(np.median(e_base[m].abs())),
                  mean_abs=[float(e_unc[m].abs().mean()), float(e_cor[m].abs().mean()), float(e_base[m].abs().mean())])
        res[name] = r_
        log(f"  {name}: n={r_['n']} median|e| uncorrected {100*r_['uncorrected']:.1f} %, corrected {100*r_['corrected']:.1f} % "
            f"(with per-T offset {100*r_['corrected_with_offset']:.1f} %), baseline {100*r_['baseline']:.1f} %")
    OUT[key] = res


# --------------------------------------------------------------------------
# (i) provenance, (iii) ambiguities
# --------------------------------------------------------------------------
def provenance():
    log("\n== (i) provenance of the N87 table ==")
    exe = Path(sys.executable).parent / "aipe-magnetics-db"
    rec = json.loads(subprocess.run([str(exe), "record", "measurement.princeton-magnet-n87-core-loss"],
                                    check=True, capture_output=True, text=True).stdout)
    src = rec["evidence"][0]
    res = dict(license=rec["license"], source=src["reference"], locator=src["locator"],
               source_commit=rec["provenance"]["source_commit"], upstream_sha256=src["sha256"],
               rows_sha256=rec["extensions"]["aipe.table"]["rows_sha256"],
               row_count=rec["extensions"]["aipe.table"]["row_count"],
               quality=rec["quality"])
    import aipe_magnetics_database
    hits = list(Path(aipe_magnetics_database.__file__).parent.rglob("princeton-magnet-n87-core-loss.jsonl"))
    if hits:
        res["rows_sha256_recomputed"] = hashlib.sha256(hits[0].read_bytes()).hexdigest()
        res["rows_sha256_match"] = res["rows_sha256_recomputed"] == res["rows_sha256"]
    for k, v in res.items():
        log(f"  {k}: {v}")
    OUT["provenance"] = res


def ambiguities(d, sets):
    log("\n== (iii) sensitivity to the reading of the definitions (N87) ==")
    res = {}
    nz = d[d.w != "sinusoidal"]
    res["max_duty_offset_from_0.1_grid"] = float(max((nz.dp - nz.dp.round(1)).abs().max(),
                                                     (nz.dn - nz.dn.round(1)).abs().max()))
    res["rows_0_lt_absH_le_2"] = int(((d.H != 0) & d.zero).sum())
    res["rows_H_exactly_0"] = int((d.H == 0).sum())
    res["H_values_counts"] = {str(k): int(v) for k, v in d.H.round().value_counts().sort_index().items()}
    box = d.held & (d.B >= 0.10) & (d.B <= 0.20) & d.tri50
    r = {}
    for T in TEMPS:
        bmax = float(d.B[(d.w == "sinusoidal") & (d.H == 0) & (d.Tc == T)].max())
        m0 = box & d.zero & (d.Tc == T)
        r[T] = dict(
            n=int(m0.sum()),
            freqs_kHz=sorted(int(x) for x in (d.f[m0] / 1e3).round().unique()),
            B_min=float(d.B[m0].min()), B_max=float(d.B[m0].max()),
            n_B_above_fit_range=int((m0 & (d.B > bmax)).sum()), fit_range_B_max=bmax,
            median_e_H_exactly_0=med(d.e[box & (d.H == 0) & (d.Tc == T)])[0],
            median_e_absH_le_2=med(d.e[m0])[0],
            mean_e=float(d.e[m0].mean()),
            median_e_rows_inside_fit_range=med(d.e[m0 & (d.B <= bmax)])[0],
            median_e_100kHz_only=med(d.e[m0 & ((d.f - 1e5).abs() < 2e3)])[0],
            median_e_B_0p12_0p17=med(d.e[m0 & (d.B >= 0.12) & (d.B <= 0.17)]),
        )
        log(f"  design box {T} degC: n={r[T]['n']} at {r[T]['freqs_kHz']} kHz, B {r[T]['B_min']:.4f}..{r[T]['B_max']:.4f} T; "
            f"rows above the set's fitted B range (<= {bmax:.4f} T): {r[T]['n_B_above_fit_range']}; median e: "
            f"|H|<=2 {pct(r[T]['median_e_absH_le_2'])}, H==0 {pct(r[T]['median_e_H_exactly_0'])}, mean {pct(r[T]['mean_e'])}, "
            f"inside fit range {pct(r[T]['median_e_rows_inside_fit_range'])}, 100 kHz only {pct(r[T]['median_e_100kHz_only'])}, "
            f"0.12-0.17 T {pct(r[T]['median_e_B_0p12_0p17'][0])} (n={r[T]['median_e_B_0p12_0p17'][1]}) %")
    res["design_box"] = r
    log(f"  duty values off the 0.1 grid by at most {res['max_duty_offset_from_0.1_grid']:.1e}; "
        f"rows with 0 < |H| <= 2 A/m: {res['rows_0_lt_absH_le_2']}")
    OUT["ambiguities"] = res


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scratch", default=os.environ.get(
        "CHECKER_SCRATCH", str(Path(tempfile.gettempdir()) / "topic001-checker")),
        help="directory for the exported tables and the raw design-tool results")
    ap.add_argument("--record", default=os.environ.get("AIPE_WORKFLOWS_RECORD"),
                    help="magnetics-design-result.json of the published reference design "
                         "(AIPE-Workflows examples/dab-10kw/results-linux/tasks/magnetics-transformer-design)")
    ap.add_argument("--skip-design", action="store_true", help="skip the design-tool runs of C8")
    args = ap.parse_args()
    scratch = Path(args.scratch)
    scratch.mkdir(parents=True, exist_ok=True)

    d = load("n87", scratch)
    OUT["n87_csv_sha256"] = hashlib.sha256(export_table("n87", scratch).read_bytes()).hexdigest()
    OUT["n87_rows"] = len(d)
    sets = shipped_sets("n87")
    d["p2"] = m2(d, sets, "n87")
    d["e"] = d.p2 / d.P - 1
    log(f"N87 rows {len(d)}, held-out {int(d.held.sum())}, development {int((~d.held).sum())}")

    sanity()
    pt = tool_crosscheck(d)
    c1(d, sets)
    c2(d)
    c3(d)
    c4(d)
    c5res = c5(d)
    Ve, Ae = c6(sets, c5res)
    c7(d)
    dt = d.assign(p2=pt)
    dt["e"] = dt.p2 / dt.P - 1
    c7(dt, key="C7_tool_M2", title="C7 variant: M2 taken from the tool's evaluator on every row")
    log("\n== C3 development rows with the tool's evaluator (variant) ==")
    v = {}
    for name, wm in wave_masks(dt).items():
        v[name] = {T: med(dt.e[~dt.held & wm & dt.zero & (dt.Tc == T)])[0] for T in TEMPS}
        log(f"  development  {name:16s} " + " ".join(pct(v[name][T]) for T in TEMPS))
    OUT["C3_dev_tool_M2"] = v
    c9(scratch)
    provenance()
    ambiguities(d, sets)
    if not args.skip_design:
        if not args.record:
            raise SystemExit("C8 needs --record (or AIPE_WORKFLOWS_RECORD); use --skip-design to leave it out")
        import recompute_design
        recompute_design.RECORD = Path(args.record)
        OUT["C8"] = recompute_design.run(d, Ve, Ae, scratch, log, interp_perfreq, interp_griddata)
    (HERE / "recomputed.json").write_text(json.dumps(OUT, indent=1, default=float) + "\n")
    log("\nwritten", HERE / "recomputed.json")


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    main()
