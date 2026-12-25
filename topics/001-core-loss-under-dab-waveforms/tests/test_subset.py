"""Runs the one reproduce command on a small subset (N87; the held-out band in full, every 25th row elsewhere) and checks that every stage
produces its files and that the sanity anchors that do not depend on the row count pass."""
import json
import subprocess
import sys
from pathlib import Path

TOPIC = Path(__file__).resolve().parents[1]


def test_pipeline_on_subset(tmp_path):
    out = tmp_path / "results"
    run = subprocess.run([sys.executable, str(TOPIC / "src" / "run_all.py"), "--subset", "--results", str(out)],
                         capture_output=True, text=True)
    assert run.returncode == 0, run.stdout[-2000:] + run.stderr[-2000:]
    for name in ("anchors.json", "map_dev_by_waveform_T.csv", "correction_fit_dev.json", "map_heldout_by_waveform_T.csv",
                 "correction_heldout.csv", "heldout_verdicts.json", "design_fixed_published.csv", "design_bias_sensitivity.csv",
                 "design_consequence.json", "MANIFEST.json"):
        assert (out / name).is_file(), name
    for name in ("fig1_design_point_error.png", "fig2_error_vs_dwell.png", "fig3_dc_bias.png"):
        assert (out / "figures" / name).stat().st_size > 10_000
    anchors = json.loads((out / "anchors.json").read_text())
    independent = [c for c in anchors["checks"] if "refitted" not in c["anchor"] and "refit" not in c["anchor"]]
    assert independent and all(c["pass"] for c in independent)
    design = json.loads((out / "design_consequence.json").read_text())
    assert design["comparisons"]["B_90degC_covered"]["tool"]["selected"]["core_name"] == "E 70/33/32"


def test_compare_measured_verdicts():
    import pandas as pd
    sys.path.insert(0, str(TOPIC / "src"))
    from compare_measured import compare
    pred = pd.DataFrame([{"id": "P1", "predicted": 10.0, "band_low": 8.0, "band_high": 12.0, "igse_shipped": 14.0}])
    meas = pd.DataFrame([{"prediction_id": "P1", "value": 9.0, "uncertainty": 0.5}, {"prediction_id": "P1", "value": 14.0, "uncertainty": 0.5},
                         {"prediction_id": "P1", "value": 9.0, "uncertainty": 3.0}])
    assert list(compare(meas, pred).verdict) == ["confirmed", "refuted", "inconclusive"]
