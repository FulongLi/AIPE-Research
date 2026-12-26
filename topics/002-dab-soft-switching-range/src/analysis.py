"""Maps, boundaries, sensitivities and loss consequence for topic 002.

Criterion A and the currents used by criterion B come from ``aipe_electrical`` (v0.6.0) itself.
Criterion C is ``model.solve``. Device losses other than the turn-on loss come from
``aipe-devices switch-losses`` on the Component Stress that ``aipe-electrical`` writes.
"""

from __future__ import annotations

import csv
import json
import math
import subprocess
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from aipe_electrical.topologies.dab import sps

from devices import NOMINAL_FORM, RESULTS, fit_all, linear_cap
from model import Bridge, Converter, solve

# Reference design, AIPE-Workflows v0.5.1 examples/dab-10kw: specification.yaml (voltages, turns
# ratio, series inductance, dead time), README "feedback example D" (magnetising inductance from the
# window FEM), device table (C4MS047120K on the 800 V bridge, C3M0025065K on the 400 V bridge).
BASE = dict(v1=800.0, v2=400.0, n=2.0, f=100e3, L=35e-6, lm=5.18e-3, lm_side=2, td=200e-9,
            form=NOMINAL_FORM, qscale=1.0, c_node=0.0)
P_RATED = 10e3
ZVS_FRACTION = 0.05          # zero-voltage switched if v_ds at turn-on <= 5 % of the bus voltage

_CAPS = None


def caps():
    global _CAPS
    if _CAPS is None:
        _CAPS = fit_all()
    return _CAPS


def converter(**kw) -> Converter:
    c = {**BASE, **kw}
    cs = caps()
    cap1 = cs["bridge1"][c["form"]].scaled(c["qscale"])
    cap2 = cs["bridge2"][c["form"]].scaled(c["qscale"])
    return Converter(Bridge(c["v1"], 1.0, cap1, c["c_node"]), Bridge(c["v2"], c["n"], cap2, c["c_node"]),
                     c["f"], c["L"], c["lm"], c["lm_side"], c["td"])


FIELDS = ["v2", "phi_cmd_deg", "p_link", "vres1", "vres2", "i_on1", "i_on2", "diode1", "diode2",
          "e_leg1", "e_leg2", "p_hard1", "p_hard2", "i_rms", "converged"]


def _row(args):
    cfg, v2, phis = args
    cv = converter(**{**cfg, "v2": v2})
    out, guess = [], None
    for deg in phis:
        s = solve(cv, math.radians(deg), guess=guess)
        guess = (s.i0, s.im0)
        out.append([v2, deg, s.p_link, s.tr1.v_res, s.tr2.v_res, s.tr1.i_out, s.tr2.i_out,
                    int(s.tr1.diode_conducting), int(s.tr2.diode_conducting), s.tr1.e_leg, s.tr2.e_leg,
                    s.p_hard1, s.p_hard2, s.i_rms, int(s.converged)])
    return out


def plane(cfg: dict, v2s, phis, pool: Pool | None) -> np.ndarray:
    """Criterion C on a grid of port-2 voltage and commanded phase shift. Shape (len(v2s), len(phis), fields)."""
    jobs = [(cfg, float(v2), [float(p) for p in phis]) for v2 in v2s]
    rows = pool.map(_row, jobs) if pool else [_row(j) for j in jobs]
    return np.array(rows)


def write_plane(path: Path, arr: np.ndarray):
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for row in arr.reshape(-1, arr.shape[-1]):
            w.writerow([f"{x:.9g}" for x in row])


def col(arr, name):
    return arr[..., FIELDS.index(name)]


# ---------------------------------------------------------------- criterion C on the power axis

def forward_curves(row: np.ndarray, vbus1: float):
    """Power and turn-on voltage fractions along the phase sweep, forward direction, power increasing."""
    p = col(row, "p_link")
    f1 = col(row, "vres1") / vbus1
    f2 = col(row, "vres2") / row[0, 0]
    return p, f1, f2


def boundary_power(p: np.ndarray, frac: np.ndarray, p_min=100.0, p_max=P_RATED) -> float:
    """Lowest power above which the bridge stays zero-voltage switched (frac <= 5 %), by interpolation.

    Returns p_min if it is soft everywhere in [p_min, p_max], and inf if it is still hard at p_max.
    """
    sel = (p >= 0.0)
    p, frac = p[sel], frac[sel]
    order = np.argsort(p, kind="stable")
    p, frac = p[order], frac[order]
    hard = np.where((frac > ZVS_FRACTION) & (p <= p_max))[0]
    if hard.size == 0:
        return p_min
    k = hard[-1]
    if k == len(p) - 1 or p[k + 1] > p_max and frac[k + 1] > ZVS_FRACTION:
        return math.inf
    if frac[k + 1] > ZVS_FRACTION:
        return math.inf
    x0, x1, y0, y1 = p[k], p[k + 1], frac[k], frac[k + 1]
    pb = x0 + (x1 - x0) * (y0 - ZVS_FRACTION) / (y0 - y1) if y0 != y1 else x1
    return max(pb, p_min)


def frac_at_power(p: np.ndarray, frac: np.ndarray, targets: np.ndarray) -> np.ndarray:
    """Turn-on voltage fraction at given powers. Where the power does not move with the commanded
    phase shift (dead band), the first phase shift reaching that power is taken."""
    sel = p >= -50.0
    p, frac = p[sel], frac[sel]
    pm = np.maximum.accumulate(p)
    keep = np.r_[True, np.diff(pm) > 1e-6]
    return np.interp(targets, pm[keep], frac[keep])


# ---------------------------------------------------------------- criteria A and B (tool currents)

def criteria_ab(cfg: dict, v2: float, power: float) -> dict:
    """Soft-switching verdicts of criteria A, B1 and B2 for both bridges at a forward power."""
    c = {**BASE, **cfg}
    op = _op_for_power(c, v2, power)
    sc = sps.switching_currents(op)
    i1 = -sc.primary_switching_current                       # positive when in the soft direction
    i2 = sc.secondary_switching_current_primary_referred     # primary-referred, positive when soft
    cs = caps()
    cap1 = cs["bridge1"][c["form"]].scaled(c["qscale"])
    cap2 = cs["bridge2"][c["form"]].scaled(c["qscale"])
    L = c["L"]
    e1, e2 = float(cap1.e(c["v1"])), float(cap2.e(v2))
    q1, q2 = float(cap1.q(c["v1"])), float(cap2.q(v2))
    el1 = 0.5 * L * i1 * i1 if i1 > 0 else 0.0
    el2 = 0.5 * L * i2 * i2 if i2 > 0 else 0.0
    return {
        "phi_deg": math.degrees(op.phi_rad), "i1": i1, "i2": i2,
        "A1": i1 > 0, "A2": i2 > 0,
        "A1_tool": bool(sc.primary_zvs_current_direction_ok), "A2_tool": bool(sc.secondary_zvs_current_direction_ok),
        "B1_1": el1 >= 4 * e1, "B1_2": el2 >= 4 * e2,
        # forward power: bridge 1 leads (its transition is opposed by n*V2), bridge 2 lags (assisted)
        "B2_1": el1 >= 2 * q1 * c["n"] * v2, "B2_2": i2 > 0,
    }


def _op_for_power(c: dict, v2: float, power: float):
    kw = dict(v1=c["v1"], v2=v2, turns_ratio_np_ns=c["n"], f_sw=c["f"], l_series_total=c["L"])
    phi = sps.phase_shift_for_power(p=power, **kw)
    if c["lm"] and c["lm_side"] == 2:
        kw["l_magnetising"] = c["lm"]
    return sps.SpsOperatingPoint(phi_rad=phi, **kw)


def ab_boundaries(cfg: dict, v2: float, powers: np.ndarray) -> dict:
    """Boundary power per bridge under A, B1, B2 from the verdicts on a fine power grid."""
    verdicts = [criteria_ab(cfg, v2, float(p)) for p in powers]
    out = {}
    for key in ("A1", "A2", "B1_1", "B1_2", "B2_1", "B2_2"):
        ok = np.array([v[key] for v in verdicts])
        hard = np.where(~ok)[0]
        if hard.size == 0:
            out[key] = float(powers[0])
        elif hard[-1] == len(powers) - 1:
            out[key] = math.inf
        else:
            out[key] = float(0.5 * (powers[hard[-1]] + powers[hard[-1] + 1]))
    return out


# ---------------------------------------------------------------- losses from the tool chain

_CLI = "import sys; from {} import main; sys.exit(main())"

def tool_losses(v2: float, power: float, tj_K: float = 398.15) -> dict:
    """Switch losses as the tool chain gives them: Component Stress from aipe-electrical, evaluated
    by aipe-devices switch-losses (turn-on loss zero for events the stress marks soft)."""
    c = BASE
    with tempfile.TemporaryDirectory() as tmp:
        stress = Path(tmp) / "stress.json"
        subprocess.run([sys.executable, "-c", _CLI.format("aipe_electrical.interfaces.cli"), "dab-sps", "stress",
                        "--v1", str(c["v1"]), "--v2", str(v2), "--turns-ratio-np-ns", str(c["n"]),
                        "--f-sw", str(c["f"]), "--l-series-total", str(c["L"]), "--power", str(power),
                        "--l-magnetising", str(c["lm"]), "--output", str(stress)],
                       check=True, capture_output=True)
        cmd = [sys.executable, "-c", _CLI.format("aipe_devices.cli"), "switch-losses", "--stress", str(stress),
               "--assign", "class.primary-bridge-switch=wolfspeed_c4ms047120k",
               "--assign", "class.secondary-bridge-switch=wolfspeed_c3m0025065k", "--tj", str(tj_K)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        extrapolated = False
        if not r.stdout.strip():
            # the manufacturer model of the 650 V part ends at a 400 V bus; above it the tool must extrapolate
            r = subprocess.run(cmd + ["--allow-extrapolation"], capture_output=True, text=True)
            extrapolated = True
    # exit status 1 with a printed result only says that a component is unavailable (reverse recovery of a
    # hard event); the "complete" flag is carried along
    doc = json.loads(r.stdout)["result"]
    out = {"switch_loss_total_W": doc["total_loss"], "tool_evaluation_complete": doc["complete"],
           "tool_extrapolated_beyond_model_envelope": extrapolated}
    for cl in doc["classes"]:
        side = "bridge1" if "primary" in cl["symmetry_class"] else "bridge2"
        out[f"{side}_loss_W"] = cl["class_loss"]
        out[f"{side}_events"] = cl["result"]["stress"]["events"]
        out[f"{side}_turn_on_W"] = 4 * sum(comp["value"] for comp in cl["result"]["components"]
                                           if "turn_on" in comp["name"] and comp.get("available"))
    return out
