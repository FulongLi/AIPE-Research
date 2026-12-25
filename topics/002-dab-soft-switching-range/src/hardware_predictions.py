"""Predictions handed to the hardware stage, each with a band: results/hardware_predictions.csv.

The band is the envelope of criterion C over the uncertainty factors of the pre-registration
(output charge +-20 %, dead time +-20 ns, series inductance +-5 %, 100 pF stray capacitance per
switching node, the two alternative capacitance forms), each evaluated at the same port power.
"""

from __future__ import annotations

import csv
import math
from multiprocessing import Pool

import analysis as an
from devices import FORMS, NOMINAL_FORM, RESULTS
from model import solve

# id, port-2 voltage (V), power (W), dead time (s); ordered as in HARDWARE-STAGE.md
POINTS = [
    ("W1", 400.0, 2000.0, 200e-9), ("W2", 400.0, 7500.0, 200e-9), ("W3", 400.0, 4000.0, 200e-9),
    ("W4", 400.0, 2000.0, 100e-9), ("W5", 400.0, 3000.0, 100e-9),
    ("W6", 350.0, 5000.0, 200e-9), ("W7", 350.0, 7500.0, 200e-9),
    ("W8", 450.0, 7500.0, 200e-9), ("W9", 450.0, 10000.0, 200e-9),
    ("W10", 400.0, 1000.0, 200e-9), ("W11", 400.0, 1000.0, 100e-9), ("W12", 400.0, 3000.0, 200e-9),
]
FACTORS = [("nominal", {}), ("charge=-20%", {"qscale": 0.8}), ("charge=+20%", {"qscale": 1.2}),
           ("dead_time=-20ns", {"td_shift": -20e-9}), ("dead_time=+20ns", {"td_shift": 20e-9}),
           ("inductance=-5%", {"L": 35e-6 * 0.95}), ("inductance=+5%", {"L": 35e-6 * 1.05}),
           ("stray=100pF", {"c_node": 100e-12})] + [(f"form={f}", {"form": f}) for f in FORMS if f != NOMINAL_FORM]


def _one(args):
    pid, v2, p, td = args
    from run_all import phi_for_power
    out = {}
    for name, cfg in FACTORS:
        cfg = dict(cfg)
        cv = an.converter(v2=v2, td=td + cfg.pop("td_shift", 0.0), **cfg)
        s = solve(cv, math.radians(phi_for_power(cv, p)))
        out[name] = (s.tr1.v_res, s.tr2.v_res, s.p_hard1 + s.p_hard2)
    return pid, out


def main(jobs: int = 4):
    with Pool(jobs) as pool:
        res = dict(pool.map(_one, POINTS))
    rows = []
    for pid, v2, p, td in POINTS:
        r = res[pid]
        for k, quantity, unit in ((0, "vds_at_turn_on_800V_bridge", "V"), (1, "vds_at_turn_on_400V_bridge", "V"),
                                  (2, "turn_on_loss_both_bridges", "W")):
            vals = {n: v[k] for n, v in r.items()}
            lo, hi = min(vals, key=vals.get), max(vals, key=vals.get)
            dom = max((n for n in vals if n != "nominal"), key=lambda n: abs(vals[n] - vals["nominal"]))
            rows.append({"id": f"{pid}-{'abc'[k]}", "quantity": quantity, "unit": unit, "v2_V": v2, "power_W": p,
                         "dead_time_ns": td * 1e9, "predicted": vals["nominal"], "band_low": vals[lo], "band_high": vals[hi],
                         "dominant_factor": dom})
    # loss differences between two dead times at the same operating point (differential measurement)
    pt = {pid: (v2, p, td) for pid, v2, p, td in POINTS}
    for did, a, b in (("D1", "W1", "W4"), ("D2", "W12", "W5")):
        vals = {n: res[a][n][2] - res[b][n][2] for n, _ in FACTORS}
        lo, hi = min(vals, key=vals.get), max(vals, key=vals.get)
        dom = max((n for n in vals if n != "nominal"), key=lambda n: abs(vals[n] - vals["nominal"]))
        rows.append({"id": did, "quantity": f"turn_on_loss_difference_{a}_minus_{b}", "unit": "W", "v2_V": pt[a][0],
                     "power_W": pt[a][1], "dead_time_ns": f"{pt[a][2]*1e9:g} minus {pt[b][2]*1e9:g}",
                     "predicted": vals["nominal"], "band_low": vals[lo], "band_high": vals[hi], "dominant_factor": dom})
    with (RESULTS / "hardware_predictions.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.5g}" if isinstance(v, float) else v) for k, v in r.items()})
    return rows


if __name__ == "__main__":
    for r in main():
        print(r)
