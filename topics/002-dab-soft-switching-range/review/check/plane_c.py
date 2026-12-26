#!/usr/bin/env python3
"""Coarse plane share for criterion C from the checker's circuit boundaries (claim 6).

    python review/check/plane_c.py     (from the topic directory; reads review/results/check_boundaries.json,
                                        writes review/results/check_plane_c.json)

At each of five port-2 voltages the soft share of the power axis (100 W to 10 kW, uniform) is
(10 kW - max(boundary of bridge 1, boundary of bridge 2, 100 W)) / 9.9 kW, zero if a boundary lies above 10 kW.
The share of the plane is the trapezoidal mean over 350, 375, 400, 425, 450 V. This counts only the region
above the upper boundary as soft (the definition of the boundary), and five voltages are a coarse quadrature.
"""
import json
from pathlib import Path

R = Path(__file__).resolve().parents[1] / "results"
d = json.loads((R / "check_boundaries.json").read_text())["configurations"]
rows, shares = [], []
for v in (350, 375, 400, 425, 450):
    c = d[f"{v}V_200ns"]
    b = [c[k].get("boundary_p2_W") or 0.0 for k in ("bridge1", "bridge2")]
    pb = max(max(b), 100.0)
    share = max(0.0, 10e3 - pb) / 9900.0
    rows.append({"v2_V": v, "boundary_bridge1_W": c["bridge1"].get("boundary_p2_W"),
                 "boundary_bridge2_W": c["bridge2"].get("boundary_p2_W"), "soft_share_of_power_axis": share})
    shares.append(share)
trap = (shares[0] / 2 + sum(shares[1:-1]) + shares[-1] / 2) / 4
out = {"what": __doc__.split("\n\n")[2].replace("\n", " "), "rows": rows,
       "plane_share_all_eight_soft_pct_trapezoid": 100 * trap,
       "plane_share_all_eight_soft_pct_simpson": 100 * (shares[0] + 4 * shares[1] + 2 * shares[2] + 4 * shares[3] + shares[4]) / 12}
(R / "check_plane_c.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))
