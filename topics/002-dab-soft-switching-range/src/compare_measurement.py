"""Reruns the comparison of the hardware-stage predictions with measured results.

    python src/compare_measurement.py measurements/measured.csv

Input CSV columns: id (as in results/hardware_predictions.csv), measured (same unit),
expanded_uncertainty (same unit, k = 2), and free columns (instrument, date, notes).
Verdict per row, as written in HARDWARE-STAGE.md: confirmed if the measured value lies inside the
predicted band widened by the measurement uncertainty; refuted if it lies outside; inconclusive
if the measurement uncertainty exceeds the half-width of the band or 5 % of the bus voltage,
whichever is larger.
"""

from __future__ import annotations

import csv
import sys

from devices import RESULTS


def main(path: str):
    pred = {r["id"]: r for r in csv.DictReader(open(RESULTS / "hardware_predictions.csv"))}
    out = []
    for m in csv.DictReader(open(path)):
        p = pred[m["id"]]
        lo, hi = float(p["band_low"]), float(p["band_high"])
        x, u = float(m["measured"]), float(m["expanded_uncertainty"])
        floor = 0.05 * (800.0 if "800V" in p["quantity"] else float(p["v2_V"])) if p["unit"] == "V" else 0.0
        if u > max(0.5 * (hi - lo), floor):
            verdict = "inconclusive"
        elif lo - u <= x <= hi + u:
            verdict = "confirmed"
        else:
            verdict = "refuted"
        out.append({"id": m["id"], "quantity": p["quantity"], "predicted": p["predicted"], "band_low": lo, "band_high": hi,
                    "measured": x, "expanded_uncertainty": u, "verdict": verdict})
    w = csv.DictWriter(sys.stdout, fieldnames=list(out[0].keys()))
    w.writeheader()
    w.writerows(out)
    with open(RESULTS / "measurement_comparison.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)


if __name__ == "__main__":
    main(sys.argv[1])
