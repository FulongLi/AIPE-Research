#!/usr/bin/env python3
"""Checker's check of the existing tool's Level 2 summary value at commanded 8 degrees (claim C9).

    python review/check/level2_summary.py <path to AIPE-Workflows examples/dab-10kw/level2-circuit-spec.yaml>

(from the topic directory; needs aipe-electrical v0.6.0 and ngspice; writes
review/results/check_level2_summary.json). Runs `aipe-electrical dab-sim run` on the reference Level 2
specification with port 2 as a voltage source, 8 degrees, 4000 steps per period, 40 periods, analytic start,
then compares the summary's v_ds_before_turn_on of S1 with the waveform around the last S1 gate edge.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sim"))
import dabsim  # noqa: E402

spec = yaml.safe_load(Path(sys.argv[1]).read_text())
spec.update(phi_deg=8.0, port2={"type": "voltage_source"}, name="checker-level2-phi8")
spec["sim"].update(max_step_fraction=4000, cycles=40)
spec["sim"].pop("initial_series_current", None)
with tempfile.TemporaryDirectory(prefix="l2_") as tmp:
    sp, out = Path(tmp) / "spec.yaml", Path(tmp) / "out"
    sp.write_text(yaml.safe_dump(spec, sort_keys=False))
    subprocess.run(["aipe-electrical", "dab-sim", "run", "--spec", str(sp), "--out", str(out), "--analytic-start"],
                   check=True, capture_output=True)
    summary = json.loads((out / "summary.json").read_text())
    w = dabsim.read_raw(out / "circuit.raw")
t, T = w["time"], 1.0 / spec["f_sw"]
t_on = 39 * T + 0.75 * T + spec["dead_time"] / 2          # 7.5 V crossing of the last S1 gate ramp
vds = w["v(p_pos)"] - w["v(a)"]
m = (t > t_on - 12e-9) & (t < t_on + 1e-9)
k = int(np.argmax(vds[m]))
res = {"what": "aipe-electrical v0.6.0 Level 2 circuit (linear 187 pF, 1 mH, 400 V source on port 2, "
               "commanded 8 degrees): summary value against the waveform; evidence type: circuit simulation",
       "summary_v_ds_before_turn_on_S1_V": summary["switches"][0]["v_ds_before_turn_on"]["values_V"],
       "summary_zvs_overview": summary["zvs_overview"],
       "waveform_vds_S1_V": {f"{dt * 1e9:+.0f} ns": float(np.interp(t_on + dt, t, vds))
                             for dt in (-40e-9, -20e-9, -10e-9, -5e-9, 0.0, 5e-9)},
       "gate_voltage_V": {f"{dt * 1e9:+.0f} ns": float(np.interp(t_on + dt, t, w["v(g1)"]))
                          for dt in (-10e-9, -5e-9, 0.0, 5e-9)},
       "waveform_peak_vds_S1_in_gate_ramp_V": float(vds[m][k]),
       "peak_time_relative_to_gate_crossing_s": float(t[m][k] - t_on),
       "gate_voltage_at_peak_V": float(w["v(g1)"][m][k])}
(Path(__file__).resolve().parents[1] / "results" / "check_level2_summary.json").write_text(json.dumps(res, indent=1) + "\n")
print(json.dumps(res, indent=1))
