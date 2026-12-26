#!/usr/bin/env python3
"""Checker's waveform, loss-balance and external-anchor checks (claims 7, 8, 10).

    python review/check/mechanism.py     (from the topic directory, ngspice on PATH; about 4 minutes on 4 cores;
                                          writes review/results/check_mechanism.json)

1. Mechanism at 400 V: for the falling transition of bridge 1 in the last period, times measured from the
   start of the gate-off ramp: when the bridge voltage completes its swing (incoming diodes start to
   conduct), when the series current crosses zero, and the drain-source voltage at gate-on.
2. Loss balance at 400 V: P1 - P2 of the circuit, minus resistive conduction loss estimated from the RMS
   series current, against 2 f sum(E_leg) with E_leg from the charge and energy balance of the recorded
   turn-on voltages. Also the voltage and loss interpolated to 1, 2 and 3 kW.
4. Turn-on voltage of bridge 1 at 450 V interpolated to 10 kW.
3. External anchor: one scan with turns ratio 1.6, 720 uH magnetising inductance and 450 V on port 2. The
   devices are those of the AIPE design, not the parts of the published design.
"""
from __future__ import annotations

import json
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sim"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dabsim  # noqa: E402
import devices  # noqa: E402
from closed_form import e_leg  # noqa: E402

RESULTS = Path(__file__).resolve().parents[1] / "results"
SC, _ = devices.load_scalars()
MODELS = {k: devices.fit(v)[0] for k, v in SC.items()}
F = 100e3


def circuit(**kw):
    return dabsim.with_devices(dabsim.Circuit(**kw), SC, MODELS)


def mech(args):
    phi, dead, work = args
    c = circuit(v2=400.0, phi_deg=phi, dead_time=dead)
    ss = dabsim.run_steady_state(c, f"m_{phi:g}_{dead * 1e9:g}".replace(".", "p"), work, keep_waveforms=True)
    w, T = ss.waveforms, c.period
    t = w["time"]
    t_off = t[-1] - T + T / 4 - dead / 2 - c.edge / 2          # start of the gate-off ramp of S1, S4
    t_on = t_off + dead                                        # start of the gate-on ramp of S2, S3
    m = (t >= t_off) & (t <= t_on)
    tt, va, il = t[m] - t_off, w["v(a)"][m], w["i(vil)"][m]
    idi = w["i(vdi_s2)"][m]
    done = np.where(idi > 0.05)[0]
    zero = np.where(il <= 0)[0]
    t_swing = float(tt[done[0]]) if len(done) else None
    slope = (c.v1 + c.n * c.v2) / c.l_series
    out = {"phi_deg": phi, "dead_time_s": dead, "p2_W": ss.last["p2_W"],
           "series_current_at_gate_off_A": float(il[0]),
           "swing_completed_after_s": t_swing,
           "series_current_when_swing_completed_A": float(il[done[0]]) if len(done) else None,
           "series_current_zero_after_s": float(tt[zero[0]]) if len(zero) else None,
           "minimum_v_a_in_dead_time_V": float(va.min()),
           "v_a_at_gate_on_V": float(va[-1]), "series_current_at_gate_on_A": float(il[-1]),
           "vds_on_max_b1_V": ss.last["vds_on_max_b1_V"],
           "slope_A_per_s": slope}
    if t_swing is not None:
        out["current_needed_by_rule_A"] = slope * (dead - t_swing)
        out["current_slope_after_swing_A_per_s"] = float(
            (il[min(done[0] + 20, len(il) - 1)] - il[done[0]]) / (tt[min(done[0] + 20, len(il) - 1)] - tt[done[0]]))
    return out


def loss(args):
    phi, work = args
    c = circuit(v2=400.0, phi_deg=phi)
    ss = dabsim.run_steady_state(c, f"l_{phi:g}".replace(".", "p"), work)
    L = ss.last
    e = 0.0
    for tr in L["transitions"]:
        mod, bus = (MODELS["primary"], c.v1) if tr["bridge"] == 1 else (MODELS["secondary"], c.v2)
        e += sum(e_leg(mod, bus, d["vds_at_turn_on_V"]) for d in tr["incoming"].values())
    r_eq = c.r_series_p + 2 * c.r_on_p + c.n ** 2 * (c.r_series_s + 2 * c.r_on_s)
    return {"phi_deg": phi, "p1_W": L["p1_W"], "p2_W": L["p2_W"], "vds_on_max_b1_V": L["vds_on_max_b1_V"],
            "vds_on_max_b2_V": L["vds_on_max_b2_V"], "loss_circuit_W": L["p1_W"] - L["p2_W"],
            "conduction_estimate_W": L["il_rms_A"] ** 2 * r_eq,
            "turn_on_loss_from_balance_W": F * e,
            "turn_on_loss_bridge1_from_balance_W": 4 * F * e_leg(MODELS["primary"], c.v1, L["vds_on_max_b1_V"])}


def anchor(args):
    phi, work = args
    c = circuit(v2=450.0, phi_deg=phi, n=1.6, l_m=720e-6)
    ss = dabsim.run_steady_state(c, f"a_{phi:g}".replace(".", "p"), work)
    L = ss.last
    return {"phi_deg": phi, "p2_W": L["p2_W"], "vds_on_max_b1_V": L["vds_on_max_b1_V"],
            "vds_on_max_b2_V": L["vds_on_max_b2_V"], "converged": ss.converged,
            "b2_outgoing_diodes_conducting": any(t["outgoing_diodes_conducting"] for t in L["transitions"]
                                                 if t["bridge"] == 2)}


def at450(args):
    phi, work = args
    ss = dabsim.run_steady_state(circuit(v2=450.0, phi_deg=phi), f"h_{phi:g}".replace(".", "p"), work)
    return {"phi_deg": phi, "p2_W": ss.last["p2_W"], "vds_on_max_b1_V": ss.last["vds_on_max_b1_V"],
            "converged": ss.converged}


def main():
    if dabsim.ngspice_path() is None:
        print("skipped: ngspice not found")
        return 0
    with tempfile.TemporaryDirectory(prefix="dab_mech_") as tmp, ThreadPoolExecutor(4) as ex:
        work = Path(tmp)
        f1 = ex.map(mech, [(phi, d, work) for d in (200e-9, 100e-9) for phi in (6.0, 8.0, 10.0, 11.0, 12.0, 13.0, 15.0)])
        f2 = ex.map(loss, [(phi, work) for phi in (3.0, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0)])
        f3 = ex.map(anchor, [(phi, work) for phi in (0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 14.0)])
        f4 = ex.map(at450, [(phi, work) for phi in (19.5, 19.75, 20.0, 20.25, 20.5, 20.75, 21.0)])
        m, l, a, h = list(f1), list(f2), list(f3), list(f4)
    at = {}
    p = [r["p2_W"] for r in l]
    for target in (1000.0, 2000.0, 3000.0):
        if min(p) <= target <= max(p):
            at[f"{target:g}W"] = {k: float(np.interp(target, p, [r[k] for r in l])) for k in
                                  ("phi_deg", "vds_on_max_b1_V", "turn_on_loss_bridge1_from_balance_W",
                                   "loss_circuit_W", "conduction_estimate_W")}
    out = {"what": "Checker's circuit; evidence type: circuit simulation", "mechanism_400V_bridge1_falling": m,
           "loss_balance_400V": l, "loss_balance_interpolated_to_power": at,
           "loss_note": "interpolation in power is only meaningful where power rises with phase shift; "
                        "p2 must be monotonic over the listed points",
           "external_anchor_n1p6_Lm720uH_450V_AIPE_devices": a,
           "bridge1_at_450V_near_10kW": h,
           "bridge1_vds_on_at_450V_10kW_V": float(np.interp(10e3, [r["p2_W"] for r in h],
                                                            [r["vds_on_max_b1_V"] for r in h]))}
    (RESULTS / "check_mechanism.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
