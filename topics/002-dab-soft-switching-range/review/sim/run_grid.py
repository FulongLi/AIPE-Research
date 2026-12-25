#!/usr/bin/env python3
"""Checker's circuit simulation of the pre-registered confirmation grid.

Run from the topic directory:

    python review/sim/run_grid.py              # sanity checks, 36-point grid, time-step study (all points)
    python review/sim/run_grid.py --subset     # 4 points, files with suffix _subset (full results untouched)

Outputs go to review/results/. Needs ngspice on PATH; without it the script prints
"skipped: ngspice not found" and exits with status 0. Device scalars are read through aipe_devices when
AIPE_DEVICES_DATA is set, otherwise from review/results/device_scalars_checker.json.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import platform
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dabsim  # noqa: E402
import devices  # noqa: E402

RESULTS = Path(__file__).resolve().parents[1] / "results"

GRID = [(v2, phi) for v2 in (350.0, 400.0, 450.0)
        for phi in (0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 15.0, 22.5)]
GRID += [(400.0, phi) for phi in (-3.0, -6.0, -10.0)]
SUBSET = [(400.0, 22.5), (400.0, 3.0), (350.0, 3.0), (450.0, 10.0)]
# points with partial voltage at turn-on in the reference run, for the capacitance-shape sensitivity
SHAPE_POINTS = [(350.0, 5.0), (350.0, 6.0), (350.0, 8.0), (400.0, 0.0), (400.0, 1.0), (400.0, 3.0),
                (400.0, 6.0), (400.0, 8.0), (400.0, 10.0), (400.0, 15.0), (450.0, 15.0), (450.0, 22.5),
                (400.0, -3.0), (400.0, -10.0)]
EXAMPLE_POINT = (400.0, 3.0)
T_MAX = 1e-9   # maximum time step of the grid runs; the time-step study uses T_MAX / 2


def _clean_log(text: str) -> str:
    keep = []
    for ln in text.splitlines():
        if "raw file" in ln or "DRAM" in ln or "program size" in ln or "pages" in ln or ln.startswith("Stack"):
            continue
        if ln.strip():
            keep.append(ln.rstrip())
    return "\n".join(keep)


# ----------------------------------------------------------------------------------------------- sanity checks
def sanity_ideal(workdir: Path) -> dict:
    """Capacitances removed, dead time close to zero, negligible resistances: lossless single phase shift."""
    tiny = devices.CossModel(1e-12, 0.0, 1.0, 0.0, 1.0)   # 1 pF per device, only to keep the nodes defined
    c = dabsim.Circuit(v2=400.0, phi_deg=22.5, l_m=1.0, coss_p=tiny, coss_s=tiny, dead_time=4e-9, edge=2e-9,
                       r_on_p=1e-3, r_on_s=1e-3, r_series_p=1e-4, r_series_s=1e-4, t_max=T_MAX)
    ss = dabsim.run_steady_state(c, "sanity_ideal", workdir, first_cycles=6, next_cycles=4, max_stages=3,
                                 keep_waveforms=True)
    w, T = ss.waveforms, c.period
    t_end = w["time"][-1]
    lead = c.dead_time / 2 + c.edge / 2                                # outgoing devices are gated off here
    t1 = t_end - T + T / 4 - lead                                       # just before bridge 1 is gated off
    t2 = t1 + c.t_phi                                                   # just before bridge 2 is gated off
    i1 = float(np.interp(t1, w["time"], w["i(vil)"]))
    # at the falling edge of bridge 2 the series current is -100/7 A (it leaves node c); compare magnitudes
    i2 = -float(np.interp(t2, w["time"], w["i(vil)"]))
    wl = 2 * math.pi * c.f_sw * c.l_series
    phi = math.radians(c.phi_deg)
    p_ref = c.v1 * c.n * c.v2 * phi * (math.pi - phi) / (math.pi * wl)
    i_ref = 100.0 / 7.0
    # Between the two switching instants the lossless current falls with (V1 + n V2) / L, so `lead` before the
    # bridge-2 instant its magnitude is lower than 100/7 A by that slope times `lead`.
    i2_ref = i_ref - (c.v1 + c.n * c.v2) / c.l_series * lead
    return {
        "what": "Output capacitance removed (1 pF linear per device left for conditioning), dead time 4 ns "
                "(gate ramps 2 ns), on-resistances 1 mOhm, series resistances 0.1 mOhm, magnetising inductance "
                "1 H, 800 V / 400 V, 22.5 degrees",
        "reference": "lossless single-phase-shift closed form P = V1 n V2 phi (pi - phi) / (pi w L); series "
                     "current 100/7 A at the switching instant of bridge 1 (flat top of the current at matched "
                     "voltages) and, in magnitude, at that of bridge 2; both sampled 3 ns before the ideal "
                     "instant, where the outgoing devices are gated off, which for bridge 2 lies on the slope "
                     "(V1 + n V2) / L and lowers the lossless value to the stated reference",
        "p_reference_W": p_ref, "p1_W": ss.last["p1_W"], "p2_W": ss.last["p2_W"],
        "p2_relative_error": ss.last["p2_W"] / p_ref - 1, "p1_relative_error": ss.last["p1_W"] / p_ref - 1,
        "series_current_at_bridge1_switching_A": i1, "series_current_reference_bridge1_A": i_ref,
        "current_relative_error_bridge1": i1 / i_ref - 1,
        "series_current_magnitude_at_bridge2_sampling_A": i2, "series_current_reference_bridge2_sampling_A": i2_ref,
        "current_relative_error_bridge2": i2 / i2_ref - 1,
        "tolerance": {"power": 0.005, "current_bridge1": 0.005, "current_bridge2": 0.01,
                      "note": "bridge-2 tolerance is wider because the remaining 4 ns dead time moves the "
                              "bridge-1 voltage edge by up to 3 ns, i.e. 0.14 A on that slope"},
        "pass": bool(abs(ss.last["p2_W"] / p_ref - 1) < 0.005 and abs(ss.last["p1_W"] / p_ref - 1) < 0.005
                     and abs(i1 / i_ref - 1) < 0.005 and abs(i2 / i2_ref - 1) < 0.01),
        "t_max_s": c.t_max, "steady_state_stages": ss.stages,
    }


def sanity_resonant(workdir: Path, scalars: dict) -> dict:
    """One resonant transition with a constant capacitance against the closed form.

    The capacitance is built with the same two elements as a device (linear capacitor for one half, charge
    B-source with differentiating capacitor and F-source for the other half), so the test exercises the
    charge-injection mechanism of the grid netlists with a law whose answer is known.
    """
    L, V, e, i0 = 35e-6, 800.0, 700.0, 3.0
    C = scalars["primary"].co_tr_F     # one bridge seen by the series path: two legs in series, each 2 C
    w0, z0 = 1 / math.sqrt(L * C), math.sqrt(L / C)
    t_stop = 150e-9
    out = {"what": "u(t) - e = (V - e) cos(w0 t) - Z0 I0 sin(w0 t); L = 35 uH, C = Co(tr) of the primary "
                   "device, V = 800 V, e = 700 V, I0 = 3 A, 0 to 150 ns",
           "L_H": L, "C_F": C, "V_V": V, "e_V": e, "I0_A": i0, "Z0_ohm": z0, "w0_rad_s": w0, "runs": []}
    for t_max in (T_MAX, T_MAX / 2):
        c = dabsim.Circuit(t_max=t_max)
        net = "\n".join([
            "* resonant transition, constant capacitance, charge-injection mechanism",
            f"Ve en 0 DC {e}",
            f"Lr u en {L} IC={i0}",
            f"Chalf u 0 {C / 2:.10g} IC={V}",
            f"Bq q 0 V={dabsim.QSCALE * C / 2:.10g}*V(u)",
            f"Cq q qs {1 / dabsim.QSCALE:.10g} IC={dabsim.QSCALE * C / 2 * V:.10g}",
            "Vq qs 0 DC 0",
            "Fq u 0 Vq 1",
            dabsim.options_line(c),
            ".save v(u) i(Lr)",
            f".tran {c.t_print:.10g} {t_stop:.10g} 0 {t_max:.10g} uic",
            ".end", ""])
        w, _ = dabsim.run_netlist(net, workdir, f"sanity_resonant_{t_max:g}")
        t = w["time"]
        ref = e + (V - e) * np.cos(w0 * t) - z0 * i0 * np.sin(w0 * t)
        err = np.abs(w["v(u)"] - ref)
        out["runs"].append({"t_max_s": t_max, "points": int(len(t)),
                            "max_abs_error_V": float(err.max()),
                            "max_abs_error_fraction_of_V": float(err.max() / V),
                            "u_at_end_V": float(w["v(u)"][-1]), "u_reference_at_end_V": float(ref[-1])})
    out["tolerance_fraction_of_V"] = 0.005
    out["pass"] = bool(out["runs"][0]["max_abs_error_fraction_of_V"] < 0.005)
    return out


def sanity_device(workdir: Path, scalars: dict, models: dict) -> dict:
    """Single off-state device: integrate the terminal current of a voltage ramp and compare with the scalars."""
    out = {"what": "Voltage ramp 0 -> V_hi in 1 us across one complete switch (gate off): integral of i dt and "
                   "of v i dt from the simulated waveform against Co(tr) V, Co(er) V^2 / 2 and E_oss",
           "tolerance": 0.01, "devices": {}}
    ok = True
    for side, sc in scalars.items():
        c = dabsim.Circuit(t_max=T_MAX)
        v_hi = max(sc.eoss_at_V, sc.coss_at_V, sc.co_range_V)
        lines = ["* single-device output-capacitance test", f"Vt dd 0 PWL(0 0 1e-6 {v_hi:g})", "Vg g_x 0 DC 0"]
        lines += dabsim.switch_lines(c, "x", "dd", "0", sc.rds_on_ohm, models[side], 0.0)
        lines += [dabsim.options_line(c), ".save v(dd) i(Vt)", f".tran {c.t_print:g} 1e-6 0 {c.t_max:g} uic",
                  ".end", ""]
        w, _ = dabsim.run_netlist("\n".join(lines), workdir, f"sanity_device_{side}")
        t, v, i = w["time"], w["v(dd)"], -w["i(vt)"]
        q = np.concatenate(([0.0], np.cumsum(0.5 * (i[1:] + i[:-1]) * np.diff(t))))
        en = np.concatenate(([0.0], np.cumsum(0.5 * (v[1:] * i[1:] + v[:-1] * i[:-1]) * np.diff(t))))
        q_r, e_r, e_o = (float(np.interp(x, v, y)) for x, y in
                         ((sc.co_range_V, q), (sc.co_range_V, en), (sc.eoss_at_V, en)))
        ref_q, ref_e, ref_o = sc.co_tr_F * sc.co_range_V, 0.5 * sc.co_er_F * sc.co_range_V ** 2, sc.eoss_J
        # small-signal capacitance at the C_oss voltage from the ramp current
        dvdt = v_hi / 1e-6
        c_at = float(np.interp(sc.coss_at_V - 1.0, v, i)) / dvdt
        d = {"device_id": sc.device_id,
             "charge_to_range_C": q_r, "charge_reference_Co_tr_C": ref_q, "charge_relative_error": q_r / ref_q - 1,
             "energy_to_range_J": e_r, "energy_reference_Co_er_J": ref_e, "energy_relative_error": e_r / ref_e - 1,
             "energy_to_eoss_voltage_J": e_o, "eoss_reference_J": ref_o, "eoss_relative_error": e_o / ref_o - 1,
             "capacitance_near_coss_voltage_F": c_at, "coss_reference_F": sc.coss_F,
             "coss_relative_error": c_at / sc.coss_F - 1}
        d["pass"] = bool(max(abs(d[k]) for k in d if k.endswith("relative_error")) < 0.01)
        ok = ok and d["pass"]
        out["devices"][side] = d
    out["pass"] = ok
    return out


# ------------------------------------------------------------------------------------------------- grid runs
def base_circuit(scalars: dict, models: dict, v2: float, phi: float, t_max: float) -> dabsim.Circuit:
    return dabsim.with_devices(dabsim.Circuit(v2=v2, phi_deg=phi, t_max=t_max), scalars, models)


def run_point(args) -> dict:
    scalars, models, v2, phi, workdir, with_half = args
    name = f"v{v2:g}_phi{phi:g}".replace("-", "m").replace(".", "p")
    t0 = time.time()
    c = base_circuit(scalars, models, v2, phi, T_MAX)
    ss = dabsim.run_steady_state(c, name, workdir)
    rec = {"v2_V": v2, "phi_deg": phi, "converged": ss.converged, "stages": ss.stages, "last": ss.last,
           "previous_cycle": {k: ss.previous[k] for k in ("p1_W", "p2_W", "vds_on_max_b1_V", "vds_on_max_b2_V")},
           "netlist": ss.netlist, "log": _clean_log(ss.log_tail), "half": None}
    if with_half:
        ch = replace(c, t_max=T_MAX / 2)
        sh = dabsim.run_steady_state(ch, name + "_half", workdir, first_cycles=4, next_cycles=4,
                                     start=ss.end_state)
        rec["half"] = {"converged": sh.converged, "stages": sh.stages, "last": sh.last}
    rec["wall_time_s"] = time.time() - t0
    return rec


def flat_row(rec: dict) -> dict:
    L = rec["last"]
    row = {"v2_V": rec["v2_V"], "phi_deg": rec["phi_deg"], "p1_W": L["p1_W"], "p2_W": L["p2_W"],
           "vds_on_max_b1_V": L["vds_on_max_b1_V"], "vds_on_max_b2_V": L["vds_on_max_b2_V"]}
    for tr in L["transitions"]:
        pre = f"b{tr['bridge']}_{tr['direction']}"
        for k, d in tr["incoming"].items():
            row[f"{pre}_vds_on_{k}_V"] = d["vds_at_turn_on_V"]
        row[f"{pre}_bridge_current_A"] = tr["bridge_current_A"]
        row[f"{pre}_outgoing_diodes_conducting"] = int(tr["outgoing_diodes_conducting"])
        row[f"{pre}_incoming_diodes_conducting"] = int(tr["incoming_diodes_conducting"])
    row["il_rms_A"] = L["il_rms_A"]
    row["mean_il_A"] = L["mean_il_A"]
    row["mean_im_A"] = L["mean_im_A"]
    row["cycle_to_cycle_vds_change_frac_of_bus"] = rec["stages"][-1]["max_vds_change_cycle_to_cycle_frac_of_bus"]
    row["cycle_to_cycle_p2_change_W"] = rec["stages"][-1]["p2_change_cycle_to_cycle_W"]
    row["stages"] = len(rec["stages"])
    row["steady_state_converged"] = int(rec["converged"])
    return row


def fmt(x):
    return f"{x:.6g}" if isinstance(x, float) else x


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        wr.writeheader()
        for r in rows:
            wr.writerow({k: fmt(v) for k, v in r.items()})


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--subset", action="store_true", help="run 4 points only; outputs get the suffix _subset")
    ap.add_argument("--jobs", type=int, default=4, help="parallel ngspice processes (default 4)")
    ap.add_argument("--no-half", action="store_true", help="skip the time-step study")
    ap.add_argument("--shape-ratio", type=float, default=None,
                    help="sensitivity run: other ratio V_b / V_a of the capacitance law (default %g); runs the "
                         "points of SHAPE_POINTS without time-step study, outputs get the suffix _ratio<R>"
                         % devices.SHAPE_RATIO)
    a = ap.parse_args()
    if dabsim.ngspice_path() is None:
        print("skipped: ngspice not found")
        return 0
    t_start = time.time()
    RESULTS.mkdir(parents=True, exist_ok=True)
    suffix = "_subset" if a.subset else ""
    ratio = devices.SHAPE_RATIO
    if a.shape_ratio is not None:
        ratio, suffix, a.no_half = a.shape_ratio, f"_ratio{a.shape_ratio:g}", True
    scalars, origin = devices.load_scalars()
    fits = {side: devices.fit(s, ratio) for side, s in scalars.items()}
    models = {side: f[0] for side, f in fits.items()}

    with tempfile.TemporaryDirectory(prefix="dab_checker_") as tmp:
        work = Path(tmp)
        sanity = {
            "ngspice": dabsim.ngspice_version(),
            "ideal_single_phase_shift": sanity_ideal(work),
            "resonant_transition_constant_capacitance": sanity_resonant(work, scalars),
            "single_device_output_capacitance": sanity_device(work, scalars, models),
        }
        sanity["pass"] = all(v["pass"] for v in sanity.values() if isinstance(v, dict))
        (RESULTS / f"sim_sanity{suffix}.json").write_text(json.dumps(sanity, indent=2) + "\n")
        print(f"sanity: pass={sanity['pass']}  "
              f"P2 err {sanity['ideal_single_phase_shift']['p2_relative_error']:+.2e}, "
              f"I err {sanity['ideal_single_phase_shift']['current_relative_error_bridge1']:+.2e}, "
              f"resonant max err {sanity['resonant_transition_constant_capacitance']['runs'][0]['max_abs_error_fraction_of_V']:.2e} of V")
        if not sanity["pass"]:
            print("sanity checks failed; grid not run")
            return 1

        points = SUBSET if a.subset else (SHAPE_POINTS if a.shape_ratio is not None else GRID)
        jobs = [(scalars, models, v2, phi, work, not a.no_half) for v2, phi in points]
        with ThreadPoolExecutor(max_workers=a.jobs) as ex:
            recs = []
            for rec in ex.map(run_point, jobs):
                L = rec["last"]
                print(f"v2={rec['v2_V']:g} phi={rec['phi_deg']:g}: P2={L['p2_W']:.0f} W  "
                      f"Vds_on b1={L['vds_on_max_b1_V']:.1f} V b2={L['vds_on_max_b2_V']:.1f} V  "
                      f"stages={len(rec['stages'])} conv={rec['converged']} ({rec['wall_time_s']:.0f} s)", flush=True)
                recs.append(rec)

    write_csv(RESULTS / f"sim_grid{suffix}.csv", [flat_row(r) for r in recs])

    # time-step study
    ts_rows, worst = [], {1: 0.0, 2: 0.0}
    for r in recs:
        if r["half"] is None:
            continue
        A, B = r["last"], r["half"]["last"]
        row = {"v2_V": r["v2_V"], "phi_deg": r["phi_deg"], "t_max_s": T_MAX, "t_max_half_s": T_MAX / 2}
        for b, bus in ((1, 800.0), (2, r["v2_V"])):
            row[f"vds_on_max_b{b}_V"] = A[f"vds_on_max_b{b}_V"]
            row[f"vds_on_max_b{b}_half_V"] = B[f"vds_on_max_b{b}_V"]
            # largest change over the individual devices and both transition directions
            dmax = max(abs(ta["incoming"][k]["vds_at_turn_on_V"] - tb["incoming"][k]["vds_at_turn_on_V"])
                       for ta, tb in zip(A["transitions"], B["transitions"]) if ta["bridge"] == b
                       for k in ta["incoming"])
            row[f"max_device_change_b{b}_V"] = dmax
            row[f"max_device_change_b{b}_pct_of_bus"] = 100 * dmax / bus
            worst[b] = max(worst[b], 100 * dmax / bus)
        row["p2_W"], row["p2_half_W"] = A["p2_W"], B["p2_W"]
        row["p2_change_W"] = B["p2_W"] - A["p2_W"]
        row["half_run_converged"] = int(r["half"]["converged"])
        row["within_1pct_of_bus"] = int(max(row["max_device_change_b1_pct_of_bus"],
                                            row["max_device_change_b2_pct_of_bus"]) < 1.0)
        ts_rows.append(row)
    if ts_rows:
        write_csv(RESULTS / f"sim_timestep{suffix}.csv", ts_rows)

    if a.shape_ratio is None:
        example = next((r for r in recs if (r["v2_V"], r["phi_deg"]) == EXAMPLE_POINT), recs[0])
        (RESULTS / f"example_netlist{suffix}.cir").write_text(example["netlist"])
        with (RESULTS / f"sim_solver_logs{suffix}.txt").open("w") as f:
            for r in recs:
                f.write(f"===== v2={r['v2_V']:g} V, phi={r['phi_deg']:g} deg, "
                        f"last stage of {len(r['stages'])} =====\n")
                f.write(r["log"] + "\n")

    c0 = base_circuit(scalars, models, 400.0, 0.0, T_MAX)
    meta = {
        "what": "Checker's independent switched circuit simulation of the dual active bridge with "
                "voltage-dependent output capacitance and dead time; evidence type: circuit simulation",
        "command": "python review/sim/run_grid.py" + (" --subset" if a.subset else "")
                   + (f" --shape-ratio {a.shape_ratio:g}" if a.shape_ratio is not None else ""),
        "ngspice": dabsim.ngspice_version(),
        "python": platform.python_version(), "numpy": np.__version__,
        "device_scalars_origin": origin,
        "device_scalars": {side: asdict(s) for side, s in scalars.items()},
        "coss_fit": {side: f[1] for side, f in fits.items()},
        "circuit": {k: v for k, v in asdict(c0).items() if k not in ("coss_p", "coss_s", "v2", "phi_deg")},
        "on_resistance_source": "database 25 degC typical R_DS(on) of each device (record ids in device_scalars)",
        "solver": {"options": dabsim.options_line(c0), "t_max_s": T_MAX, "t_max_half_s": T_MAX / 2,
                   "note": "trtol = 1e6 disables the truncation-error step control, so the step is t_max except "
                           "for the restart after source breakpoints; accuracy is shown by the time-step study"},
        "steady_state": "repeated transients from period boundaries; the period means of the series and "
                        "magnetising currents (zero in the half-wave-symmetric steady state) are subtracted "
                        "from the end state before the next stage; converged when both means are below 2 mA "
                        "and every turn-on voltage changes by less than 0.2 % of its bus voltage between the "
                        "last two periods",
        "sampling": "drain-source voltage of each incoming device and bridge current at the start of the gate "
                    "ramp of the incoming devices (nominal gate instant minus half the ramp time), where the "
                    "channel conductance is still the off value; a source breakpoint puts a data point there",
        "sign_conventions": "phi > 0: bridge-2 gate pattern delayed; p1 = power leaving port 1, p2 = power "
                            "entering port 2, each as bus voltage times the charge through the source in the "
                            "last period (integrated inside the circuit) divided by the period; bridge-1 current = series-inductor current out of "
                            "node a; bridge-2 current = transformer secondary current into node c "
                            "(secondary amperes)",
        "grid_points": len(recs),
        "time_step_study": {"worst_change_b1_pct_of_bus": worst[1], "worst_change_b2_pct_of_bus": worst[2],
                            "criterion_pct_of_bus": 1.0,
                            "pass": bool(ts_rows and worst[1] < 1.0 and worst[2] < 1.0)} if ts_rows else None,
        "all_converged": all(r["converged"] for r in recs),
        "wall_time_s": round(time.time() - t_start, 1),
        "points": [{k: r[k] for k in ("v2_V", "phi_deg", "converged", "stages", "last", "previous_cycle", "half")}
                   for r in recs],
    }
    (RESULTS / f"sim_grid{suffix}.json").write_text(json.dumps(meta, indent=1) + "\n")
    print(f"done in {meta['wall_time_s']} s; all converged: {meta['all_converged']}; "
          f"time-step study: {meta['time_step_study']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
