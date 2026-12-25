"""Compare measured results with the hardware predictions:  python src/compare_measured.py measured.csv

Input columns: prediction_id, value, uncertainty, unit, core_temperature_degC, method, note.
Verdict per line: confirmed inside the band; refuted outside; inconclusive if the measurement uncertainty
exceeds the half-width of the band.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402


def compare(measured: pd.DataFrame, predictions: pd.DataFrame) -> pd.DataFrame:
    p = predictions.set_index("id")
    rows = []
    for m in measured.itertuples():
        q = p.loc[m.prediction_id]
        half = (q.band_high - q.band_low) / 2.0
        if m.uncertainty > half:
            verdict = "inconclusive"
        elif q.band_low <= m.value <= q.band_high:
            verdict = "confirmed"
        else:
            verdict = "refuted"
        rows.append({"prediction_id": m.prediction_id, "measured": m.value, "uncertainty": m.uncertainty, "predicted": q.predicted,
                     "band_low": q.band_low, "band_high": q.band_high, "igse_shipped": q.igse_shipped, "verdict": verdict})
    return pd.DataFrame(rows)


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    out = compare(pd.read_csv(argv[0]), pd.read_csv(common.RESULTS / "hardware_predictions.csv"))
    out.to_csv(common.RESULTS / "hardware_comparison.csv", index=False, float_format="%.5g")
    print(out.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
