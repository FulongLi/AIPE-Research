"""Runs the one reproduce command on a small subset (about one minute).

The parts that need ngspice (the Level 2 anchor and the checker's circuit simulation) are skipped
by the command itself where ngspice is absent.
"""

import json
import subprocess
import sys
from pathlib import Path

TOPIC = Path(__file__).resolve().parents[1]


def test_subset_run():
    r = subprocess.run([sys.executable, str(TOPIC / "src" / "run_all.py"), "--subset"], cwd=TOPIC,
                       capture_output=True, text=True, timeout=1500)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    out = TOPIC / "results" / "subset"
    anchors = json.loads((out / "anchors.json").read_text())
    assert anchors["analytical_rated_point"]["pass"]
    assert anchors["resonant_transition_constant_capacitance"]["pass"]
    frac = json.loads((out / "plane_fraction.json").read_text())["all_eight_soft_percent"]
    # the charge-and-dead-time criterion never calls more of the plane soft than the current-direction rule
    assert frac["C"] <= frac["A"]
    assert json.loads((out / "convergence.json").read_text())["pass"]
    assert (out / "efficiency.csv").exists() and (out / "sensitivities.csv").exists()
