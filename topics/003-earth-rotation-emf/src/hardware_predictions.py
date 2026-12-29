"""Hardware-stage numbers. Writes results/hardware_predictions.csv and results/power.json.

"predicted" is what standard theory gives at equal contact temperatures (route A: zero), with a
band set by the measurement; "claim" is eq. (25) with the published spread of its inputs."""
import csv
import json
import sys
from math import cos, pi, radians, sin
from pathlib import Path

import numpy as np

from anchor_eq25 import MU0, P, U, eq25

ROOT = Path(__file__).resolve().parents[1]
E_, N, UPV = np.eye(3)
B_DIR = cos(radians(57.5)) * N - sin(radians(57.5)) * UPV
DRAWS = 100_000


def claim(plane, tilt, **kw):
    """Eq. (25) for an axis in a vertical plane: value, 5 and 95 percentiles (uV, size only).
    Uses the parts of v and B across the axis; field along the axis and end effects are left out."""
    axis = cos(radians(tilt)) * plane + sin(radians(tilt)) * UPV
    vp = E_ - (E_ @ axis) * axis
    vn = np.linalg.norm(vp)
    q = {**P, "v": P["v"] * vn, "B": P["B"] * abs(np.cross(vp, B_DIR) @ axis) / vn, **kw}
    rng = np.random.default_rng(3)
    s = {k: np.maximum(rng.normal(P[k], U[k], DRAWS), lo) for k, lo in (("mu_r", 500), ("sigma", .1))}
    return [float(abs(z) * 1e6) for z in (eq25(q), *np.percentile(np.abs(eq25({**q, **s})), [5, 95]))]


ROWS = [  # id, what, band of the predicted zero in uV, claim
    ("H1", "level axis, north-south against south-north, half the difference", 2.0, claim(N, 0.0)),
    ("H2", "axis inclined 32.5 deg in the east-west plane, east end up against west end up, half the difference", 2.0, claim(E_, 32.5)),
    ("H3", "published orientation in a stirred insulating bath, 0 against 180 deg, half the difference", 1.0, claim(N, 32.5)),
    ("H4", "as H3 with the bore widened to 16 mm (wall 2 mm)", 1.0, claim(N, 32.5, ratio=0.8)),
    ("H4b", "as H3 with the bore widened to 18 mm (wall 1 mm)", 1.0, claim(N, 32.5, ratio=0.9)),
]


def power():
    area = pi * 0.01 ** 2 * (1 - 0.61 ** 2)
    R = 0.279 / 2.07 / area
    out = {"published_matched_load_W": (17.3e-6) ** 2 / 4 / R, "shell_volume_m3": area * 0.299}
    out["published_W_per_m3"] = out["published_matched_load_W"] / out["shell_volume_m3"]
    best = []
    for ratio in (0.61, 0.8, 0.9):
        for b in (0.01, 0.001, 0.0001):
            sigma = 1.0 / (P["mu_r"] * MU0 * P["v"] * b)
            e = eq25({**P, "ratio": ratio, "b": b, "sigma": sigma}) / P["l"]
            best.append({"ratio": ratio, "outer_radius_mm": b * 1e3, "conductivity_S_per_m": sigma,
                         "field_V_per_m": abs(e), "W_per_m3": sigma * e * e / 4})
    out["eq25_at_reynolds_number_1"] = best
    return out


def compare(path):
    """Measured results: csv with id, value_uV, expanded_uncertainty_uV. Prints the verdict of each row."""
    rows = {r["id"]: r for r in csv.DictReader(open(ROOT / "results" / "hardware_predictions.csv"))}
    for m in csv.DictReader(open(path)):
        r, v, u = rows[m["id"]], abs(float(m["value_uV"])), float(m["expanded_uncertainty_uV"])
        band = float(r["predicted_high_uV"])
        verdict = "inconclusive" if u > band else "confirmed (zero)" if v <= band + u else "refuted (not zero)"
        fits = float(r["claim_low_uV"]) - u <= v <= float(r["claim_high_uV"]) + u
        print(f"{m['id']}: {v:.2f} +- {u:.2f} uV: {verdict}; {'inside' if fits else 'outside'} the band of eq. (25), "
              f"{float(r['claim_low_uV']):.1f} to {float(r['claim_high_uV']):.1f} uV")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        compare(sys.argv[1]); sys.exit()
    with open(ROOT / "results" / "hardware_predictions.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "quantity", "predicted_uV", "predicted_low_uV", "predicted_high_uV", "claim_uV", "claim_low_uV", "claim_high_uV"])
        for i, what, band, c in ROWS:
            w.writerow([i, what, 0, -band, band, *[f"{x:.2f}" for x in c]])
    (ROOT / "results" / "power.json").write_text(json.dumps(power(), indent=1) + "\n")
    print((ROOT / "results" / "hardware_predictions.csv").read_text()); print(json.dumps(power(), indent=0))
