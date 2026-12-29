"""Q1, route A: every number of the pre-registration. Writes results/q1_route_a.json and two csv files."""
import csv
import json
import time
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.special import jv, jvp, yv, yvp

from anchor_eq25 import P, betas, eq25
from route_a import MU0, NOM, Section

OUT = Path(__file__).resolve().parents[1] / "results"
T, STEPS, NH, NR = 60e-6, 600, 10, 10
LOADS = {"open": np.inf, "short": 0.0, "683_ohm": 683.0}
CASES = {"device": dict(vm=1, vg=1), "applied_field": dict(vm=0, vg=0, E_applied=NOM["v"] * NOM["B"]),
         "streaming": dict(vm=1, vg=0)}


def bessel_rates():
    """Slowest decay rate of each harmonic of the shell at rest, from Bessel functions."""
    a, b, mr, mu = NOM["a"], NOM["b"], NOM["mu_r"], NOM["mu_r"] * MU0
    out = {}
    for n in (1, 2, 3):
        def det(k):
            row = lambda r, s: (k * jvp(n, k * r) / mr + s * n / r * jv(n, k * r),
                                k * yvp(n, k * r) / mr + s * n / r * yv(n, k * r))
            (p, q), (u, v) = row(b, 1), row(a, -1)
            return p * v - q * u
        g = np.linspace(1, 1500, 3000); f = [det(k) for k in g]
        i = next(i for i in range(len(g) - 1) if f[i] * f[i + 1] < 0)
        k = brentq(det, g[i], g[i + 1])
        out[n] = k * k / (mu * NOM["sigma"])
    return out


def series_rates():
    from scipy.linalg import eigh
    s = Section(NH, NR, vm=0, vg=0)
    out = {}
    for h, (n, k) in enumerate(s.harm):
        if k == 1 and n <= 3:
            q = slice(h * NR, (h + 1) * NR)
            K = s.K[q, q]
            out[n] = float(eigh((K + K.T) / 2, s.M[q, q], eigvals_only=True)[0])
    return out


def own_equation():
    """Eq. (25) is l v (beta1 - <B_x>) for v_g = 0. The same shift from the full solution of that case,
    against permeability; the open circuit is used, where the wall carries no net current."""
    rows = []
    for mr in (10.0, 100.0, 1000.0, 9500.0, 1e5):
        kw = dict(mu_r=mr, sigma=NOM["sigma"] * NOM["mu_r"] / mr)          # same Reynolds number
        s = Section(NH, NR, vm=1, vg=0, **kw)
        q = {**P, **kw}
        shift = betas(q)[0] - s.report(0, *s.steady())["mean_Bx_T"]
        rows.append({"mu_r": mr, "full_solution_V": P["l"] * P["v"] * shift, "eq25_V": eq25(q)})
    return rows


def main():
    t0 = time.time()
    b1, b2 = betas(P)
    m, r2 = P["mu_r"], P["ratio"] ** 2
    b3 = P["B"] * (1 - r2) * (m * m - 1) / ((m + 1) ** 2 - r2 * (m - 1) ** 2)
    target = -P["v"] * P["l"] * (b1 - P["B"] - b3 * (NOM["b"] / NOM["d"]) ** 2)
    e25 = eq25(P)
    res = {"eq25_V": e25, "floor_threshold_V": 0.14e-6, "controls": {}, "cases": {}, "convergence": {}}
    s = Section(NH, NR, vm=0, vg=0)
    v = s.report(0, *s.steady())["mean_Bx_T"]
    res["controls"]["static_mean_Bx_T"] = {"value": v, "target": b1, "relative_error": v / b1 - 1}
    s = Section(NH, NR, vm=1, vg=0, sigma=NOM["sigma"] / 1000)
    v = s.report(0, *s.steady())["voltage_shell_lead_V"]
    res["controls"]["streaming_low_sigma_V"] = {"value": v, "target": target, "relative_error": v / target - 1}
    for slip in (1e-3, 1e-4, 1e-5):                                       # small signals near the 0.14 uV threshold
        v = Section(NH, NR, vm=1, vg=1 - slip).run(T, STEPS)[2][-1]["voltage_shell_lead_V"]
        res["controls"][f"slip_{slip:.0e}_V"] = {"value": v, "target": target * slip, "relative_error": v / (target * slip) - 1}
    solid = {}
    for name, R in LOADS.items():
        for start in ("undisturbed", "zero"):
            o = Section(NH, NR, a=0.0, Rm=R).run(T, STEPS, start)[2][-1]
            solid[f"{name}/{start}"] = o
    res["controls"]["solid_cylinder_floor"] = {
        "cases": solid, "worst_V": max(max(abs(o["voltage_shell_lead_V"]), abs(o["volume_average_emf_V"])) for o in solid.values())}
    rb, rs = bessel_rates(), series_rates()
    res["controls"]["decay_rates_per_s"] = {str(n): {"bessel": rb[n], "series": rs[n], "relative_error": rs[n] / rb[n] - 1} for n in rb}
    res["eq25_against_its_own_equation"] = own_equation()
    maps = []
    for case, kw in CASES.items():
        for name, R in LOADS.items():
            for start in ("undisturbed", "zero"):
                s = Section(NH, NR, Rm=R, **kw)
                x, xd, hist = s.run(T, STEPS, start, keep=60)
                res["cases"][f"{case}/{name}/{start}"] = {"end": hist[-1], "history": hist if name == "open" else None}
                if name == "open" and start == "undisturbed" and case != "applied_field":
                    J = NOM["sigma"] * (x[s.nA + 1] - s.V @ xd[:s.nA] - (s.vm - s.vg) * (s.Dy @ x[:s.nA]))
                    pts = [(r, f) for r in s.rho for f in s.phi]
                    maps += [(case, f"{r*1e3:.4f}", f"{np.degrees(f):.2f}", f"{j:.6e}") for (r, f), j in zip(pts, J)]
    for case, kw in CASES.items():
        base = res["cases"][f"{case}/open/undisturbed"]["end"]["voltage_shell_lead_V"]
        half = Section(NH, NR, **kw).run(T, 2 * STEPS)[2][-1]["voltage_shell_lead_V"]
        fine = Section(2 * NH, 2 * NR, **kw).run(T, STEPS)[2][-1]["voltage_shell_lead_V"]
        res["convergence"][case] = {"half_step_change_V": half - base, "double_basis_change_V": fine - base}
    sweep = []
    for g in np.linspace(0, 1, 11):
        o = Section(NH, NR, vm=1, vg=g).run(T, STEPS)[2][-1]
        sh = Section(NH, NR, vm=1, vg=g, Rm=0.0).run(T, STEPS)[2][-1]
        sweep.append((f"{g:.1f}", o["voltage_shell_lead_V"], sh["volume_average_emf_V"], sh["current_A"], o["diffusion_rms_T_per_s"]))
    res["settings"] = {"T_s": T, "steps": STEPS, "harmonics": NH, "radial": NR, "inputs": NOM, "seconds": round(time.time() - t0, 1)}
    OUT.mkdir(exist_ok=True)
    (OUT / "q1_route_a.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    for f, head, rows in (("q1_velocity_sweep.csv", ["vg_over_vm", "open_voltage_V", "short_volume_average_emf_V", "short_current_A", "diffusion_rms_T_per_s"], sweep),
                          ("q1_current_map.csv", ["case", "rho_mm", "phi_deg", "J_A_per_m2"], maps)):
        with open(OUT / f, "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(head); w.writerows(rows)
    c = res["controls"]
    print("static", c["static_mean_Bx_T"]); print("streaming, low sigma", c["streaming_low_sigma_V"])
    print("small slip", {k: v for k, v in c.items() if k.startswith("slip")})
    print("floor, V", c["solid_cylinder_floor"]["worst_V"]); print("rates", c["decay_rates_per_s"])
    for k, o in res["cases"].items():
        e = o["end"]
        print(f"{k:36s} V {e['voltage_shell_lead_V']*1e6:12.4e} uV  avg {e['volume_average_emf_V']*1e6:12.4e} uV  I {e['current_A']*1e9:11.4e} nA  diffusion {e['diffusion_rms_T_per_s']:.2e} of {e['curl_v_x_B_rms_T_per_s']:.2e} T/s")
    for r in res["eq25_against_its_own_equation"]:
        print("own equation, uV", {k: v * (1e6 if k != "mu_r" else 1) for k, v in r.items()})
    print("convergence", res["convergence"]); print("eq25 uV", e25 * 1e6, "seconds", res["settings"]["seconds"])


if __name__ == "__main__":
    main()
