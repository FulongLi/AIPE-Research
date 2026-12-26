"""Comparison of criterion C with the checker's independent circuit simulation (review/results/sim_grid.csv)."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np

from devices import RESULTS, TOPIC


def _read(path: Path):
    with path.open() as f:
        return list(csv.DictReader(f))


def main():
    sim_path = TOPIC / "review" / "results" / "sim_grid.csv"
    if not sim_path.exists():
        (RESULTS / "confirmation.json").write_text(json.dumps({"status": "no circuit simulation result present"}, indent=1) + "\n")
        return None
    pred = {(float(r["v2_V"]), float(r["phi_cmd_deg"])): r for r in _read(RESULTS / "grid_prediction.csv")}
    rows = []
    for r in _read(sim_path):
        key = (float(r["v2_V"]), float(r["phi_deg"]))
        p = pred[key]
        rows.append({"v2_V": key[0], "phi_cmd_deg": key[1],
                     "p_model_W": float(p["p_link_W"]), "p1_circuit_W": float(r["p1_W"]), "p2_circuit_W": float(r["p2_W"]),
                     "vds1_model_V": float(p["vds_on_bridge1_V"]), "vds1_circuit_V": max(float(r["vds_on_max_b1_V"]), 0.0),
                     "vds2_model_V": float(p["vds_on_bridge2_V"]), "vds2_circuit_V": max(float(r["vds_on_max_b2_V"]), 0.0)})
    for r in rows:
        r["d_vds1_over_bus"] = (r["vds1_model_V"] - r["vds1_circuit_V"]) / 800.0
        r["d_vds2_over_bus"] = (r["vds2_model_V"] - r["vds2_circuit_V"]) / r["v2_V"]
        r["d_power_over_rated"] = (r["p_model_W"] - 0.5 * (r["p1_circuit_W"] + r["p2_circuit_W"])) / 10e3
    with (RESULTS / "confirmation.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow({k: f"{v:.6g}" for k, v in r.items()})

    def boundary(v2, key_p, key_v, bus):
        pts = sorted([(r[key_p], r[key_v] / bus) for r in rows if r["v2_V"] == v2 and r["phi_cmd_deg"] >= 0])
        hard = [k for k, (_, f) in enumerate(pts) if f > 0.05]
        if not hard:
            return pts[0][0]
        k = hard[-1]
        if k == len(pts) - 1:
            return math.inf
        (x0, y0), (x1, y1) = pts[k], pts[k + 1]
        return x0 + (x1 - x0) * (y0 - 0.05) / (y0 - y1)

    bnd = []
    for v2 in (350.0, 400.0, 450.0):
        for b, bus in ((1, 800.0), (2, v2)):
            m = boundary(v2, "p_model_W", f"vds{b}_model_V", bus)
            c = boundary(v2, "p2_circuit_W", f"vds{b}_circuit_V", bus)
            bnd.append({"v2_V": v2, "bridge": b, "model_W": m, "circuit_W": c,
                        "difference_W": (m - c) if math.isfinite(m) and math.isfinite(c) else None})
    n = len(rows)
    ok1 = sum(abs(r["d_vds1_over_bus"]) <= 0.10 for r in rows) / n
    ok2 = sum(abs(r["d_vds2_over_bus"]) <= 0.10 for r in rows) / n
    pmax = max(abs(r["d_power_over_rated"]) for r in rows)
    dmax = max(abs(b["difference_W"]) for b in bnd if b["difference_W"] is not None)
    if ok1 >= 0.9 and ok2 >= 0.9 and pmax <= 0.03 and dmax <= 300:
        verdict = "confirmed"
    elif ok1 < 0.7 or ok2 < 0.7 or dmax > 1000:
        verdict = "refuted"
    else:
        verdict = "inconclusive"
    out = {"status": "compared", "points": n,
           "fraction_within_10_percent_of_bus": {"bridge1": ok1, "bridge2": ok2},
           "max_abs_difference_over_bus": {"bridge1": max(abs(r["d_vds1_over_bus"]) for r in rows),
                                           "bridge2": max(abs(r["d_vds2_over_bus"]) for r in rows)},
           "max_power_difference_over_rated": pmax,
           "boundaries_interpolated_on_the_grid": bnd, "max_boundary_difference_W": dmax,
           "note": "boundaries here are interpolated on the coarse pre-registered grid for both model and circuit, "
                   "so that like is compared with like; they are coarser than the boundaries of boundaries.csv",
           "thresholds": "confirmed: >= 90 % of points within 10 % of bus for each bridge, power within 3 % of rated, "
                         "boundaries within 300 W; refuted: < 70 % or a boundary off by more than 1 kW",
           "verdict": verdict}
    (RESULTS / "confirmation.json").write_text(json.dumps(
        json.loads(json.dumps(out, default=float).replace("Infinity", "null")), indent=1) + "\n")
    return out


if __name__ == "__main__":
    print(json.dumps(main(), indent=1, default=str))
