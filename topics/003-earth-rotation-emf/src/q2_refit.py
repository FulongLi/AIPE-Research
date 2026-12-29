"""Q2, part 1: refit of the open data as pre-registered. Writes results/q2_refit.json."""
import json
from pathlib import Path

import numpy as np

from anchor_eq25 import P, eq25
from q2_duplicates import series

ROOT = Path(__file__).resolve().parents[1]
SX, SEED, NB, BLOCKS = 0.005, 3, 10_000, (3, 6, 9)
KEEP = []                               # bootstrap samples, for ratios between data sets
SETS = {"shell_voltage": (3, "uV"), "solid_voltage": (4, "uV"), "shell_current": (5, "nA"), "shell_voltage_site_B": (7, "uV")}


def load(fig):
    d, _ = series(fig)
    out = {int(k.replace("deg", "").strip()): np.array(v, float) for k, v in d.items()}
    if fig == 5:
        del out[270]                    # copy of the 90 deg column, see PREREGISTRATION.md
    return out


def fit(groups):
    """Common slope, one offset per group; errors in both variables. groups: list of arrays
    (..., n, 3) with x, y, sy; leading axes are vectorised. Returns slope, offsets, chi2."""
    def parts(s):
        chi, off = 0.0, []
        for g in groups:
            w = 1 / (g[..., 2] ** 2 + (s[..., None] * SX) ** 2)
            r = g[..., 1] - s[..., None] * g[..., 0]
            a = (w * r).sum(-1) / w.sum(-1)
            off.append(a); chi = chi + (w * (r - a[..., None]) ** 2).sum(-1)
        return chi, off
    shape = groups[0].shape[:-2]
    lo, hi, gr = np.full(shape, 50.0), np.full(shape, 900.0), (np.sqrt(5) - 1) / 2
    for _ in range(45):
        c, d = hi - gr * (hi - lo), lo + gr * (hi - lo)
        left = parts(c)[0] < parts(d)[0]
        hi, lo = np.where(left, d, hi), np.where(left, lo, c)
    s = (lo + hi) / 2
    chi, off = parts(s)
    return s, np.stack(off, -1), chi


def combos(angles, off):
    c = {f"offset_{a}": off[..., i] for i, a in enumerate(angles)}
    c["reversing_o"] = (c["offset_180"] - c["offset_0"]) / 2
    c["constant_c"] = (c["offset_180"] + c["offset_0"]) / 2
    return c


def analyse(data):
    ang = sorted(data)
    G = [data[a] for a in ang]
    s, off, chi = fit(G)
    val = {"slope": s, **combos(ang, off)}
    n = sum(map(len, G)); dof = n - len(G) - 1
    scale = np.sqrt(chi / dof)
    rng = np.random.default_rng(SEED)
    listed = [np.stack([np.broadcast_to(g[:, 0], (NB, len(g))) + rng.normal(0, SX, (NB, len(g))),
                        g[:, 1] + rng.normal(size=(NB, len(g))) * g[:, 2], np.broadcast_to(g[:, 2], (NB, len(g)))], -1) for g in G]
    samples = {}
    for block in BLOCKS:
        boot = []
        for g in G:
            m = len(g); k = int(np.ceil(m / block))
            idx = (rng.integers(0, m, (NB, k))[..., None] + np.arange(block)).reshape(NB, -1)[:, :m] % m
            boot.append(g[idx])
        sb, ob, _ = fit(boot)
        samples[block] = {"slope": sb, **combos(ang, ob)}
    sl, ol, _ = fit(listed)
    L = {"slope": sl, **combos(ang, ol)}
    KEEP.append(samples)
    out = {}
    for k, v in val.items():
        half = {"listed_errors": 1.96 * L[k].std(), "scaled_by_residuals": 1.96 * L[k].std() * scale}
        iv = {m: [float(v - h), float(v + h)] for m, h in half.items()}
        for block, B in samples.items():
            iv[f"blocks_of_{block}"] = np.percentile(B[k], [2.5, 97.5]).tolist()
        wide = max(iv, key=lambda m: iv[m][1] - iv[m][0]); w = iv[wide]
        e = {"value": float(v), "interval_95": w, "widest": wide, "all": iv}
        if k != "slope":
            e["statement"] = "present" if w[0] * w[1] > 0 else ("shown to be small" if min(w) > -3 and max(w) < 3 else "undetermined")
            if w[0] * w[1] > 0 and min(w) > -3 and max(w) < 3:
                e["statement"] = "present but small"
        out[k] = e
    lo = {k: [np.inf, -np.inf] for k in val}
    for i in range(len(G)):
        for j in range(len(G[i])):
            H = [np.delete(g, j, 0) if ii == i else g for ii, g in enumerate(G)]
            ss, oo, _ = fit(H)
            for k, v in {"slope": ss, **combos(ang, oo)}.items():
                lo[k] = [min(lo[k][0], float(v)), max(lo[k][1], float(v))]
    res, free, ols, mean = [], {}, {}, {}
    for i, a in enumerate(ang):
        g = G[i]; r = g[:, 1] - s * g[:, 0] - off[i]; res.append(r)
        fs, fo, _ = fit([g]); free[a] = [float(fs), float(fo[0])]
        ols[a] = np.polyfit(g[:, 0], g[:, 1], 1).tolist()
        mean[a] = float(g[:, 0].mean())
    r = np.concatenate(res)
    lag = float(sum((q[1:] * q[:-1]).sum() for q in res) / sum((q * q).sum() for q in res))
    return {"fit": out, "bins": {str(a): len(g) for a, g in data.items()}, "chi2_per_dof": float(chi / dof),
            "scatter_sd": float(np.sqrt((r ** 2).sum() / dof)), "scatter_by_orientation": {str(a): float(q.std(ddof=1)) for a, q in zip(ang, res)},
            "neighbour_correlation_of_residuals": lag, "leave_one_out_range": lo, "free_slopes_and_offsets": free,
            "least_squares_slopes_and_offsets": ols, "mean_temperature_difference_K": mean,
            "shift_of_all_offsets_for_0.0065_K_shared_error": float(0.0065 * s)}


if __name__ == "__main__":
    R = {k: {"unit": u, **analyse(load(f))} for k, (f, u) in SETS.items()}
    v, i = R["shell_voltage"]["fit"], R["shell_current"]["fit"]
    R["resistance_ohm"] = {"from_slopes": v["slope"]["value"] / i["slope"]["value"] * 1e3,
                           "from_reversing_offsets": v["reversing_o"]["value"] / i["reversing_o"]["value"] * 1e3, "published": 683}
    ratios = {"interval_from_slopes": [], "interval_from_reversing_offsets": [], "ratio_slopes_over_offsets": [], "slope_shell_over_solid": []}
    for block in BLOCKS:
        kv, kb, ki = (KEEP[n][block] for n in range(3))
        rs, ro = kv["slope"] / ki["slope"] * 1e3, kv["reversing_o"] / ki["reversing_o"] * 1e3
        for name, z in zip(ratios, (rs, ro, rs / ro, kv["slope"] / kb["slope"])):
            ratios[name].append(np.percentile(z, [2.5, 97.5]).tolist())
    R["resistance_ohm"]["ratio"] = R["resistance_ohm"]["from_slopes"] / R["resistance_ohm"]["from_reversing_offsets"]
    R["slope_shell_over_solid"] = v["slope"]["value"] / R["solid_voltage"]["fit"]["slope"]["value"]
    R["ratio_intervals_95"] = {k: {"by_block": dict(zip(map(str, BLOCKS), q)), "widest": max(q, key=lambda w: w[1] - w[0])} for k, q in ratios.items()}
    area = np.pi * 0.01 ** 2 * (1 - 0.61 ** 2)
    R["eq25_with_conductivity_from_slopes_uV"] = eq25({**P, "sigma": 0.279 / R["resistance_ohm"]["from_slopes"] / area}) * 1e6
    R["reproduced_within_3uV_of_17.3"] = abs(v["reversing_o"]["value"] - 17.3) <= 3
    (ROOT / "results" / "q2_refit.json").write_text(json.dumps(R, indent=1) + "\n")
    for k in SETS:
        d = R[k]; print(f"\n{k} [{d['unit']}] chi2/dof {d['chi2_per_dof']:.2f} scatter {d['scatter_sd']:.1f} neighbour corr {d['neighbour_correlation_of_residuals']:.2f}")
        for q, e in d["fit"].items():
            l = d["leave_one_out_range"][q]
            print(f"  {q:12s} {e['value']:8.2f}  95% [{e['interval_95'][0]:.2f}, {e['interval_95'][1]:.2f}] ({e['widest']}) leave-one-out [{l[0]:.2f}, {l[1]:.2f}] {e.get('statement','')}")
        print("  free", {a: [round(z, 1) for z in q] for a, q in d["free_slopes_and_offsets"].items()}, "\n  OLS", {a: [round(z, 1) for z in q] for a, q in d["least_squares_slopes_and_offsets"].items()})
        print("  mean dT", {a: round(z, 3) for a, z in d["mean_temperature_difference_K"].items()}, "scatter by orientation", {a: round(z, 1) for a, z in d["scatter_by_orientation"].items()})
    print("\nresistance", R["resistance_ohm"], R["slope_shell_over_solid"], json.dumps(R["ratio_intervals_95"], indent=1), R["eq25_with_conductivity_from_slopes_uV"], "reproduced", R["reproduced_within_3uV_of_17.3"])
