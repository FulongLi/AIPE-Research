#!/usr/bin/env python3
"""Checker's boundary search with the circuit of review/sim (claims 1 to 4, 6, 7, 8, 10).

    python review/check/boundaries.py        (from the topic directory, ngspice on PATH; about 15 minutes on
                                              4 cores; writes review/results/check_boundaries.json and
                                              review/results/check_scans.csv)

For each configuration (port-2 voltage, dead time) the commanded phase shift is scanned coarsely, then finely
inside the interval that holds the highest phase shift at which a bridge is still above 5 % of its bus
voltage at gate turn-on. The boundary power is the port-2 power interpolated linearly to the 5 % line between
the two adjacent fine points. Above the reported boundary every scanned point up to the end of the scan is
soft (checked, flagged otherwise).
"""
from __future__ import annotations

import csv
import json
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sim"))
import dabsim  # noqa: E402
import devices  # noqa: E402

RESULTS = Path(__file__).resolve().parents[1] / "results"
COARSE = [0.0, 1.5, 3.0, 4.5, 6.0, 7.5, 9.0, 10.5, 12.0, 13.5, 15.0, 16.5, 18.0, 19.5, 21.0, 22.5, 24.0]
CONFIGS = [  # (v2, dead time, label)
    (400.0, 200e-9, "400V_200ns"), (400.0, 100e-9, "400V_100ns"), (400.0, 150e-9, "400V_150ns"),
    (400.0, 300e-9, "400V_300ns"), (350.0, 200e-9, "350V_200ns"), (375.0, 200e-9, "375V_200ns"),
    (425.0, 200e-9, "425V_200ns"), (450.0, 200e-9, "450V_200ns"),
]
SC, _ = devices.load_scalars()
MODELS = {k: devices.fit(v)[0] for k, v in SC.items()}


def circuit(v2, dead, phi, **kw):
    return dabsim.with_devices(dabsim.Circuit(v2=v2, phi_deg=phi, dead_time=dead, **kw), SC, MODELS)


def run(args):
    v2, dead, phi, t_max, work = args
    name = f"b_{v2:g}_{dead * 1e9:g}_{phi:g}_{t_max * 1e9:g}".replace(".", "p").replace("-", "m")
    ss = dabsim.run_steady_state(circuit(v2, dead, phi, t_max=t_max), name, work)
    L = ss.last
    return {"v2_V": v2, "dead_time_s": dead, "phi_deg": phi, "t_max_s": t_max, "converged": ss.converged,
            "p1_W": L["p1_W"], "p2_W": L["p2_W"], "vds_on_max_b1_V": L["vds_on_max_b1_V"],
            "vds_on_max_b2_V": L["vds_on_max_b2_V"], "il_rms_A": L["il_rms_A"]}


def crossing(rows, bridge, thr):
    """rows sorted by phi. Highest phi above thr -> interpolate to the next row. None if never above."""
    key = f"vds_on_max_b{bridge}_V"
    above = [i for i, r in enumerate(rows) if r[key] > thr]
    if not above:
        return None
    k = max(above)
    if k == len(rows) - 1:
        return {"boundary_p2_W": None, "note": "not soft at the end of the scan",
                "last_phi_deg": rows[k]["phi_deg"], "last_p2_W": rows[k]["p2_W"], "last_vds_V": rows[k][key]}
    a, b = rows[k], rows[k + 1]
    t = (a[key] - thr) / (a[key] - b[key])
    return {"boundary_p2_W": a["p2_W"] + t * (b["p2_W"] - a["p2_W"]),
            "boundary_p1_W": a["p1_W"] + t * (b["p1_W"] - a["p1_W"]),
            "boundary_phi_deg": a["phi_deg"] + t * (b["phi_deg"] - a["phi_deg"]),
            "bracket": [{k2: a[k2] for k2 in ("phi_deg", "p2_W", key)}, {k2: b[k2] for k2 in ("phi_deg", "p2_W", key)}],
            "all_soft_above_in_scan": all(r[key] <= thr for r in rows[k + 1:])}


def main():
    if dabsim.ngspice_path() is None:
        print("skipped: ngspice not found")
        return 0
    out = {"what": "Checker's circuit: boundary power per bridge (5 % of bus at gate turn-on); "
                   "evidence type: circuit simulation", "ngspice": dabsim.ngspice_version(),
           "method": __doc__.split("\n\n")[2].replace("\n", " "), "configurations": {}}
    all_rows = []
    with tempfile.TemporaryDirectory(prefix="dab_check_") as tmp, ThreadPoolExecutor(4) as ex:
        work = Path(tmp)
        coarse = list(ex.map(run, [(v2, dead, phi, 2e-9, work) for v2, dead, _ in CONFIGS for phi in COARSE]))
        fine_jobs, brackets = [], {}
        for v2, dead, label in CONFIGS:
            rows = [r for r in coarse if (r["v2_V"], r["dead_time_s"]) == (v2, dead)]
            for bridge, thr in ((1, 0.05 * 800.0), (2, 0.05 * v2)):
                above = [i for i, r in enumerate(rows) if r[f"vds_on_max_b{bridge}_V"] > thr]
                if above and max(above) < len(rows) - 1:
                    lo, hi = rows[max(above)]["phi_deg"], rows[max(above) + 1]["phi_deg"]
                    brackets[(label, bridge)] = (lo, hi)
                    for phi in np.linspace(lo, hi, 9):
                        job = (v2, dead, float(round(phi, 4)), 1e-9, work)
                        if job not in fine_jobs:
                            fine_jobs.append(job)
        fine = list(ex.map(run, fine_jobs))
        all_rows = coarse + fine
        for v2, dead, label in CONFIGS:
            cfg = {"v2_V": v2, "dead_time_s": dead}
            crows = [r for r in coarse if (r["v2_V"], r["dead_time_s"]) == (v2, dead)]
            for bridge, thr in ((1, 0.05 * 800.0), (2, 0.05 * v2)):
                key = f"vds_on_max_b{bridge}_V"
                if (label, bridge) in brackets:
                    lo, hi = brackets[(label, bridge)]
                    frows = sorted((r for r in fine if (r["v2_V"], r["dead_time_s"]) == (v2, dead)
                                    and lo - 1e-9 <= r["phi_deg"] <= hi + 1e-9), key=lambda r: r["phi_deg"])
                    res = crossing(frows, bridge, thr)
                    res["all_soft_above_in_coarse_scan"] = all(r[key] <= thr for r in crows if r["phi_deg"] >= hi)
                else:
                    res = crossing(crows, bridge, thr) or {"boundary_p2_W": None, "note": "soft at every scanned point"}
                res["threshold_V"] = thr
                cfg[f"bridge{bridge}"] = res
            cfg["scan_p2_range_W"] = [crows[0]["p2_W"], crows[-1]["p2_W"]]
            cfg["all_converged"] = all(r["converged"] for r in all_rows if (r["v2_V"], r["dead_time_s"]) == (v2, dead))
            out["configurations"][label] = cfg
    all_rows.sort(key=lambda r: (r["v2_V"], r["dead_time_s"], r["phi_deg"], r["t_max_s"]))
    with (RESULTS / "check_scans.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()), lineterminator="\n")
        wr.writeheader()
        for r in all_rows:
            wr.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})
    (RESULTS / "check_boundaries.json").write_text(json.dumps(out, indent=1) + "\n")
    for label, cfg in out["configurations"].items():
        print(label, {b: (cfg[b].get("boundary_p2_W"), cfg[b].get("note", "")) for b in ("bridge1", "bridge2")})
    return 0


if __name__ == "__main__":
    sys.exit(main())
