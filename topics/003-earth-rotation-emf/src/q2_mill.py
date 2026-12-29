"""Q2, part 2: the mill. Every mechanism is drawn from its prior ranges and must meet all published
conditions at once. Rules, ranges and tolerances: PREREGISTRATION.md. Writes results/q2_mill.json.
Orientation order 0, 90, 180, 270 deg: the positive clip points north (up), east, south (down), west."""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from anchor_eq25 import P, U, eq25

ROOT = Path(__file__).resolve().parents[1]
SEED, NDRAW, CHUNK, SCATTER = 3, 100_000, 5_000, 4.3
L, LC, b, S0 = 0.299, 0.279, 0.010, 417.0           # m, m, m, uV/K
TILT = np.radians(32.5)
UP, NORTH, EAST = np.sin(TILT) * np.array([1, 0, -1, 0]), np.cos(TILT) * np.array([1, 0, -1, 0]), np.array([0, 1, 0, -1.])
HOURS = np.linspace(1, 8, 15)
RANGES = {  # name: (low, high, hard low, hard high)
    "probe_share": (0, .3, 0, 1), "clip_share": (0, .6, 0, 1), "draught_mW_per_K": (0, 3, 0, None),
    "meter_offset_uV": (-1, 1, None, None), "probe_offset_K": (-.02, .02, None, None), "angle_deg": (-10, 10, None, None),
    "position_follow": (0, 1, 0, 1), "seebeck_of_field": (-.05, .05, None, None), "nernst_uV_per_K": (-10, 10, None, None),
    "saturation_T": (.4, .5, .3, None), "uneven_even": (-.1, .1, None, None), "uneven_odd": (-.1, .1, None, None),
    "flux_time_h": (1, 10, .5, None), "daily_nT": (-100, 100, None, None), "pickup_uV": (-.2, .2, None, None),
    "vertical_K_per_m": (.6, 2, 0, None), "north_K_per_m": (-1, 1, None, None), "east_K_per_m": (-1, 1, None, None),
    "mean_drift_K_per_h": (-.2, .2, None, None), "gradient_drift_K_per_m_h": (-.1, .1, None, None),
    "scan_hours": (.5, 5, .1, None), "radiation_share": (0, .6, 0, 1), "run_variation": (-.3, .3, None, None),
    "conductivity": (3, 6, 1, None), "heat_capacity_MJ": (3.3, 3.9, 2, None), "surface_W": (5, 12, 1, None)}
THERMAL = {"M1 probe": ("probe_share",), "M2 clip": ("clip_share",), "M3 probe and clip": ("probe_share", "clip_share"),
           "M4 with draught": ("probe_share", "clip_share", "draught_mW_per_K"), "M9 uneven Seebeck": ("uneven_even", "uneven_odd")}


def response(r, gain, q, a0, da, ramp, t):
    """Mode amplitudes for a drive a0 + da (1 - exp(-q t)) + ramp t, starting in balance with a0."""
    lagged = (r * np.exp(-q * t) - q * np.exp(-r * t)) / np.where(abs(r - q) < 1e-6, 1e-6, r - q)
    return gain * (a0 + da * (1 - lagged) + ramp * (t - (1 - np.exp(-r * t)) / r))


def fit(x, y, use):
    """Common slope, one offset per orientation. x, y, use: (draws, 4, points)."""
    n = np.maximum(use.sum(-1), 1)
    mx, my = (x * use).sum(-1) / n, (y * use).sum(-1) / n
    dx, dy = (x - mx[..., None]) * use, (y - my[..., None]) * use
    s = (dx * dy).sum((-1, -2)) / np.maximum((dx * dx).sum((-1, -2)), 1e-12)
    return s, my - s[:, None] * mx, use.sum(-1).min(-1) >= 5


def thermal(d, on, wall, coupling, modes, rng, n, width=1.0):
    """One piece through all runs. Returns slope, four offsets, spread between runs, validity."""
    g = lambda k: d[k]
    m = np.arange(modes) * 2 + 1.0
    A = np.pi * b * b * (1 - 0.61 ** 2 if wall else 1)
    C = g("heat_capacity_MJ") * 1e6
    lam = g("surface_W") * 2 * np.pi * b / (C * A) * 3600                        # per hour
    extra = np.zeros((n, 4))
    if "draught_mW_per_K" in on and wall:
        extra[:, ::2] = g("draught_mW_per_K")[:, None] * 1e-3 * L / A
    mu = ((g("conductivity")[:, None] + extra) / C[:, None])[..., None] * (m * np.pi / L) ** 2 * 3600   # n, 4, modes
    r = lam[:, None, None] + mu
    gain = lam[:, None, None] / r
    sgn = np.where(np.arange(modes) % 2 == 0, 1, -1)
    f = 8 / (m * np.pi) ** 2 * sgn * np.sin(m * np.pi * LC / (2 * L))             # clip-to-clip share of each mode
    f_air = LC / L
    follow = (gain * f).sum(-1)                                                  # steady: ferrite per K of air
    stand = L * (g("vertical_K_per_m")[:, None] * UP + g("north_K_per_m")[:, None] * NORTH + g("east_K_per_m")[:, None] * EAST)
    ep, ec1, ec2 = coupling
    ends = (ec1 + ec2) / 2, ec1 - ec2
    X, Y, W = [], [], []
    z = np.linspace(-LC / 2, LC / 2, 201)
    dz = z[1] - z[0]; tw = np.full(201, dz); tw[[0, -1]] /= 2
    dT = 4 * L / (m * np.pi) ** 2 * sgn * (m * np.pi / L) * np.cos(np.outer(z, m) * np.pi / L) / L
    un = [(tw[:, None] * dT * s[:, None]).sum(0) for s in (np.cos(2 * np.pi * z / L), np.sin(np.pi * z / L))]
    for run in range(3):
        per_run = lambda k, shape: rng.uniform(RANGES[k][0] * width, RANGES[k][1] * width, shape)
        D = stand * (1 + per_run("run_variation", (n, 4)))
        ramp = L * per_run("gradient_drift_K_per_m_h", (n, 4))
        drift = per_run("mean_drift_K_per_h", (n, 4))
        rho, tau = g("radiation_share")[:, None], g("scan_hours")[:, None]
        seen_stand = (1 - ep)[:, None] * follow + ep[:, None] * f_air
        seen_scan = (1 - ep)[:, None] * follow + ep[:, None] * f_air * (1 - rho)
        a0, a1 = [(rng.uniform(-.15, .15, (n, 4)) - seen_stand * D) / seen_scan for _ in range(2)]
        for t in HOURS:
            e = np.exp(-t / tau)
            scan = a0 + (a1 - a0) * (1 - e)
            q = 1 / tau[..., None]
            modes_t = response(r, gain, q, (D + a0)[..., None], (a1 - a0)[..., None], ramp[..., None], t)
            ferrite = (modes_t * f).sum(-1)
            air = f_air * (D + ramp * t + (1 - rho) * scan)
            lag = drift * (1 - np.exp(-lam[:, None] * t)) / lam[:, None]                    # mean air minus mean ferrite
            V = ferrite + ends[0][:, None] * (air - ferrite) + ends[1][:, None] * lag
            if "uneven_even" in on:
                V = V + g("uneven_even")[:, None] * (modes_t * un[0]).sum(-1) + g("uneven_odd")[:, None] * (modes_t * un[1]).sum(-1)
            x = ferrite + ep[:, None] * (air - ferrite)
            X.append(x); Y.append(V); W.append(abs(x) <= .15)
    X, Y, W = (np.stack(q, -1) for q in (X, Y, W))
    s, off, ok = fit(X, Y, W)
    res = (Y - s[:, None, None] * X - off[..., None]).reshape(n, 4, 3, -1)
    w = W.reshape(n, 4, 3, -1)
    each = (res * w).sum(-1) / np.maximum(w.sum(-1), 1)
    return s, off * S0, np.sqrt((each ** 2).mean((-1, -2))) * S0, ok


def spot_offset(d, centre, even, odd, wall, modes=24):
    """Offset in uV from an uneven Seebeck coefficient and a Gaussian spot in the air, steady state.
    The part of the voltage that follows the end-to-end difference is on the line and drops out."""
    z = np.linspace(-L / 2, L / 2, 151)
    dz = z[1] - z[0]; w = np.full(151, dz); w[[0, -1]] /= 2
    k = np.arange(modes)
    phi = np.cos(k * np.pi * (z[:, None] / L + .5))
    dphi = -(k * np.pi / L) * np.sin(k * np.pi * (z[:, None] / L + .5))
    A = np.pi * b * b * (1 - 0.61 ** 2 if wall else 1)
    air = d["spot_K"][:, None] * np.exp(-((z - centre[:, None]) / d["spot_width_m"][:, None]) ** 2 / 2)
    c = (air * w) @ phi * np.where(k == 0, 1, 2) / L
    lam = d["surface_W"] * 2 * np.pi * b / A
    c = c * (lam[:, None] / (lam[:, None] + d["conductivity"][:, None] * (k * np.pi / L) ** 2))
    in_clips = w * (abs(z) <= LC / 2)
    return S0 * ((c @ ((in_clips * np.cos(2 * np.pi * z / L)) @ dphi)) * even + (c @ ((in_clips * np.sin(np.pi * z / L)) @ dphi)) * odd)


def meets(shell, solid, drop=None):
    (s1, o1, sp1, k1), (s2, o2, sp2, k2) = shell, solid
    rev = lambda o: (o[:, 2] - o[:, 0]) / 2
    con = lambda o: (o[:, 2] + o[:, 0]) / 2
    side = lambda o, t: (abs(o[:, 1]) <= t) & (abs(o[:, 3]) <= t)
    ratio = s1 / s2
    A = {"C1": abs(rev(o1) - 17.3) <= 3, "C2": abs(con(o1)) <= 3, "C3": side(o1, 3),
         "C4": (abs(rev(o2)) <= 3) & (abs(con(o2)) <= 3) & side(o2, 3), "C5": abs(ratio - 1) <= .03, "C6": (sp1 <= SCATTER) & (sp2 <= SCATTER)}
    B = {**A, "C1": abs(rev(o1) - 16.7) <= 3, "C4": (abs(rev(o2)) <= 3.5) & (abs(con(o2)) <= 10) & side(o2, 10), "C5": (ratio >= .79) & (ratio <= .98)}
    ok = k1 & k2
    return {k: {"all": ok & np.logical_and.reduce(list(c.values())),
                **{f"without {x}": ok & np.logical_and.reduce([v for y, v in c.items() if y != x]) for x in c}} for k, c in (("A", A), ("B", B))}


def chunk(job):
    name, width, free, seed, modes, n = job
    rng = np.random.default_rng([SEED, seed])
    d = {}
    for k, (lo, hi, hl, hh) in RANGES.items():
        c, h = (lo + hi) / 2, (hi - lo) / 2 * width
        lo2, hi2 = c - h, c + h
        d[k] = rng.uniform(lo2 if hl is None else max(lo2, hl), hi2 if hh is None else min(hi2, hh), n)
    S = 1 + rng.normal(0, .05, (2, n))
    zero = (np.zeros((n, 4)), np.zeros(n), np.ones(n, bool))
    piece = lambda off, s: (s, off * np.ones((n, 4)), np.zeros(n), np.ones(n, bool))
    rev = np.array([-1, 0, 1, 0.])
    if name in THERMAL:
        on, out = THERMAL[name], []
        redraw = lambda k: rng.uniform(max(0, RANGES[k][1] / 2 * (1 - width)), min(1, RANGES[k][1] / 2 * (1 + width)), n)
        first = [d["probe_share"] if "probe_share" in on else np.zeros(n)] + [redraw("clip_share") if "clip_share" in on else np.zeros(n) for _ in range(2)]
        for i, wall in enumerate((True, False)):
            cp, dd = first, d
            if i and free:
                cp = [redraw("probe_share") if "probe_share" in on else np.zeros(n)] + [redraw("clip_share") if "clip_share" in on else np.zeros(n) for _ in range(2)]
            if i:
                # another piece, same laboratory, own Seebeck profile
                dd = {**d, "uneven_even": rng.permutation(d["uneven_even"]), "uneven_odd": rng.permutation(d["uneven_odd"])}
            s, o, sp, ok = thermal(dd, on, wall, cp, modes, rng, n, width)
            out.append((s * S[i], o * S[i][:, None], sp * S[i], ok))
        d["clip_share"], d["clip_share_other_end"] = first[1], first[2]
    elif name.startswith("eq. (25)"):
        five = "5 S/m" in name
        sg = rng.normal(5, 2.5, n) if five else rng.normal(P["sigma"], U["sigma"], n)
        d["conductivity_S_per_m"], d["mu_r"] = np.maximum(sg, .1), np.maximum(rng.normal(P["mu_r"], U["mu_r"], n), 500)
        out = [piece(-eq25({**P, "mu_r": d["mu_r"], "sigma": d["conductivity_S_per_m"]})[:, None] * 1e6 * rev, S[0]), piece(0, S[1])]
    elif name == "reference":
        d["size_uV"] = rng.uniform(-100, 100, n)
        out = [piece(d["size_uV"][:, None] * rev, S[0]), piece(0, S[1])]
    elif name == "M5 fixed offsets":
        o = [(d["meter_offset_uV"] - S0 * d["probe_offset_K"])[:, None], (rng.permutation(d["meter_offset_uV"]) - S0 * rng.permutation(d["probe_offset_K"]))[:, None]]
        out = [piece(o[i], S[i]) for i in (0, 1)]
    elif name == "M6 positions":
        out = []
        for i in (0, 1):
            ang = [np.radians(q + rng.permutation(d["angle_deg"])) for q in (145, 35)]
            h = b * (np.cos(ang[1]) - np.cos(ang[0])) * np.cos(TILT)              # clip height difference, does not turn
            y = b * (np.sin(ang[0]) - np.sin(ang[1]))
            o = S0 * d["position_follow"][:, None] * (d["vertical_K_per_m"][:, None] * h[:, None] + y[:, None] * (d["east_K_per_m"][:, None] * np.array([1, 0, -1, 0])
                - (d["vertical_K_per_m"] * np.sin(TILT) + d["north_K_per_m"] * np.cos(TILT))[:, None] * np.array([0, 1, 0, -1])))
            out.append(piece(o, S[i]))
    elif name == "M7 Seebeck of field":
        out = [piece(0, S[0] * (1 + d["seebeck_of_field"])), piece(0, S[1] * (1 + d["seebeck_of_field"] * .63))]
    elif name == "M8 Nernst":
        out = []
        for i, B in enumerate((143.3e-6, 90e-6)):
            o = d["nernst_uV_per_K"][:, None] * (B / d["saturation_T"])[:, None] * LC * (d["east_K_per_m"][:, None] * np.array([1, 0, -1, 0])
                - (d["vertical_K_per_m"] * np.sin(TILT) + d["north_K_per_m"] * np.cos(TILT))[:, None] * np.array([0, 1, 0, -1]))
            out.append(piece(o, S[i]))
    elif name == "M10 flux change":
        out = []
        for i, (B, w) in enumerate(((143.3e-6, .0078), (90e-6, .02))):
            v = 1e6 * w * LC * (B / (d["flux_time_h"] * 3600) + d["daily_nT"] * 1e-9 * B / 45e-6 / 86400)
            out.append(piece(v[:, None] * rev, S[i]))
    elif name == "M11 pick-up":
        out = [piece(np.stack([rng.permutation(d["pickup_uV"]) for _ in range(4)], -1), S[i]) for i in (0, 1)]
    elif name == "M12 uneven Seebeck, spot":
        # steady spot fixed in the room; drawn after the common ranges, so other mechanisms keep their draws
        d["spot_K"], d["spot_centre_m"] = rng.uniform(-.3 * width, .3 * width, n), rng.uniform(-L / 2, L / 2, n)
        d["spot_width_m"] = rng.uniform(max(.01, .065 - .035 * width), .065 + .035 * width, n)
        out = []
        for i, wall in enumerate((True, False)):
            e, o = [d[k] if wall else rng.permutation(d[k]) for k in ("uneven_even", "uneven_odd")]
            off = np.zeros((n, 4))
            off[:, 0] = spot_offset(d, d["spot_centre_m"], e, o, wall)
            off[:, 2] = spot_offset(d, -d["spot_centre_m"], e, o, wall)
            out.append(piece(off, S[i]))
    hit = meets(*out)
    keep = THERMAL.get(name, ()) + (("clip_share_other_end",) if "clip" in name or "draught" in name else ())
    keep += ("vertical_K_per_m", "radiation_share", "surface_W", "conductivity", "scan_hours", "north_K_per_m") if name in THERMAL else ()
    need = {k: d[k][hit["A"]["all"]] for k in keep}
    o = out[0][1]
    size = np.percentile(abs(o[:, 2] - o[:, 0]) / 2, [50, 95, 100])
    return {s: {k: int(v.sum()) for k, v in h.items()} for s, h in hit.items()}, need, size


NAMES = ["reference", "eq. (25)", "eq. (25), 5 S/m", *THERMAL, "M5 fixed offsets", "M6 positions", "M7 Seebeck of field",
         "M8 Nernst", "M10 flux change", "M11 pick-up", "M12 uneven Seebeck, spot"]


def main(draws=NDRAW, modes=12, names=NAMES):
    jobs, res = [], {}
    for name in names:
        for width in (1.0, .5, 2.0):
            for free in ((False, True) if name in THERMAL else (False,)):
                jobs += [(name, width, free, i, modes, CHUNK) for i in range(draws // CHUNK)]
    def collect(pool, jobs):
        for job, (hits, need, size) in zip(jobs, pool.imap(chunk, jobs)):
            key = (job[0], job[1], job[2])
            r = res.setdefault(key, {"draws": 0, "A": {}, "B": {}, "need": {}, "size": []})
            r["draws"] += job[5]; r["size"].append(size)
            for s in "AB":
                for k, v in hits[s].items():
                    r[s][k] = r[s].get(k, 0) + v
            for k, v in need.items():
                r["need"].setdefault(k, []).append(v)
    with Pool(2) as pool:
        collect(pool, jobs)
        # few hits: five times the draws. No hit at all in 100,000 is already far below 0.01 f0.
        few = [k for k, r in res.items() if any(0 < r[s]["all"] < 20 for s in "AB")]
        collect(pool, [(*k, i, modes, CHUNK) for k in few for i in range(draws // CHUNK, 5 * draws // CHUNK)])
    f0 = {s: {w: res["reference", w, False][s]["all"] / res["reference", w, False]["draws"] for w in (1.0,)} for s in "AB"}
    word = lambda q: "sufficient" if q >= .3 else "possible" if q >= .01 else "excluded"
    out = {"f0": {s: f0[s][1.0] for s in "AB"}, "draws": draws, "scatter_uV": SCATTER, "mechanisms": {}}
    for name in names[1:]:
        e = {}
        for s in "AB":
            q = {f"width {w}, coupling {'free' if fr else 'equal'}": r[s]["all"] / r["draws"] / f0[s][1.0]
                 for (nm, w, fr), r in res.items() if nm == name}
            words = {word(v) for v in q.values()}
            base = res[name, 1.0, False]
            e[s] = {"f_over_f0": q, "verdict": words.pop() if len(words) == 1 else "undetermined",
                    "hits_base": base[s]["all"], "draws": {f"width {w}, coupling {'free' if fr else 'equal'}": r["draws"] for (nm, w, fr), r in res.items() if nm == name}, "without": {k: v / base["draws"] / f0[s][1.0] for k, v in base[s].items() if k != "all"}}
        fr = res.get((name, 1.0, True), res[name, 1.0, False])
        e["needs_5_50_95"] = {k: np.percentile(np.concatenate(v), [5, 50, 95]).tolist() for k, v in fr["need"].items() if sum(map(len, v)) >= 10}
        e["size_of_reversing_part_uV_50_95_max"] = np.mean([s[:2] for s in base["size"]], 0).tolist() + [float(max(s[2] for s in base["size"]))]
        out["mechanisms"][name] = e
    return out


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else NDRAW
    if len(sys.argv) > 2:                    # one mechanism into the stored table; same draws as in a full run
        R = main(n, names=["reference", *[q for q in NAMES if q.startswith(sys.argv[2] + " ")]])
        path = ROOT / "results" / "q2_mill.json"
        if n == NDRAW and path.exists():
            old = json.loads(path.read_text()); assert old["f0"] == R["f0"]
            old["mechanisms"].update(R["mechanisms"]); R = old
    else:
        R = main(n)
    if n == NDRAW:
        (ROOT / "results" / "q2_mill.json").write_text(json.dumps(R, indent=1) + "\n")
    print("f0", R["f0"])
    for k, e in R["mechanisms"].items():
        print(f"{k:22s} A {e['A']['verdict']:13s} {[round(v, 3) for v in e['A']['f_over_f0'].values()]}  B {e['B']['verdict']:13s} {[round(v, 3) for v in e['B']['f_over_f0'].values()]} size {[round(v, 2) for v in e['size_of_reversing_part_uV_50_95_max']]}")
        if k in THERMAL:
            print("      A, one condition removed:", {q: round(v, 3) for q, v in e["A"]["without"].items()}, "| B:", {q: round(v, 3) for q, v in e["B"]["without"].items()})
