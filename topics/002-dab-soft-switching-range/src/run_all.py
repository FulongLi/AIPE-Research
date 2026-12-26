"""One command for topic 002: every number in results/ and every figure in figures/.

    python src/run_all.py            full run (about 25 minutes on four cores; ngspice parts need ngspice)
    python src/run_all.py --subset   small subset for the test (about one minute), written to results/subset/

Device scalars are read through the AIPE Semiconductor Database when AIPE_DEVICES_DATA points to
its release data asset (see data/fetch_data.sh); otherwise the cached results/device_scalars.json
is used.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
import shutil
import subprocess
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

sys.path.insert(0, str(Path(__file__).resolve().parent))

import analysis as an  # noqa: E402
from devices import FORMS, NOMINAL_FORM, RESULTS, TOPIC, linear_cap  # noqa: E402
from model import Bridge, Converter, solve  # noqa: E402

GRID_PHIS = [0, 1, 2, 3, 4, 5, 6, 8, 10, 15, 22.5]          # pre-registered confirmation grid
GRID = [(v2, p) for v2 in (350.0, 400.0, 450.0) for p in GRID_PHIS] + [(400.0, p) for p in (-3.0, -6.0, -10.0)]


def jdump(path: Path, obj):
    def clean(o):
        if isinstance(o, dict):
            return {k: clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [clean(v) for v in o]
        if isinstance(o, (np.floating, float)):
            return None if not math.isfinite(o) else float(o)
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, np.bool_):
            return bool(o)
        return o
    path.write_text(json.dumps(clean(obj), indent=1) + "\n")


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# ---------------------------------------------------------------------------- anchors

def anchors(out: Path, with_circuit: bool):
    res = {}
    # 1. analytical model of aipe-electrical at the rated point
    from aipe_electrical.topologies.dab import sps
    op = sps.SpsOperatingPoint(v1=800, v2=400, turns_ratio_np_ns=2, f_sw=100e3, l_series_total=35e-6,
                               phi_rad=math.radians(22.5))
    sc = sps.switching_currents(op)
    tool = {"power_W": sps.power(op), "i_switch_primary_A": sc.primary_switching_current,
            "i_switch_secondary_primary_referred_A": sc.secondary_switching_current_primary_referred,
            "max_power_W": sps.max_power(v1=800, v2=400, turns_ratio_np_ns=2, f_sw=100e3, l_series_total=35e-6),
            "i_rms_A": sps.current_rms(op)}
    z = linear_cap(1e-16)
    cv = Converter(Bridge(800, 1, z), Bridge(400, 2, z), 100e3, 35e-6, None, 2, 1e-13)
    s = solve(cv, math.radians(22.5))
    s90 = solve(cv, math.radians(90))
    mine = {"power_W": s.p_link, "i_switch_primary_A": s.i0, "i_switch_secondary_primary_referred_A": s.tr2.i_out / 2,
            "max_power_W": s90.p_link, "i_rms_A": s.i_rms}
    res["analytical_rated_point"] = {
        "tool": "aipe-electrical v0.6.0 dab-sps", "tool_values": tool, "model_c_zero_capacitance_zero_dead_time": mine,
        "relative_difference": {k: abs(mine[k] - tool[k]) / abs(tool[k]) for k in tool},
        "tolerance": 1e-6}
    res["analytical_rated_point"]["pass"] = all(v < 1e-6 for v in res["analytical_rated_point"]["relative_difference"].values())

    # 2. closed form of the resonant transition, constant capacitance.
    # Bridge 1 rises from -V with the series current I0 flowing into its node a, bridge 2 held at e2 = -V
    # (primary-referred). With x = u1 - e2: x(t) = (-V - e2) cos(w0 t) + Z0 I0 sin(w0 t); this is the form
    # u(t) - e = (V - e) cos(w0 t) - Z0 I0 sin(w0 t) of the pre-registration for the mirrored (falling) edge.
    # The equivalent capacitance seen by the inductance equals the capacitance of one device.
    # I_min = sqrt(4 C V |e2| / L) = 2 V / Z0 here.
    from model import _half_cycle
    C, L, V = 150e-12, 35e-6, 800.0
    e2 = -V
    w0, z0 = 1 / math.sqrt(L * C), math.sqrt(L / C)
    i_min = math.sqrt(4 * C * V * abs(e2) / L)
    cvc = Converter(Bridge(V, 1, linear_cap(C)), Bridge(V / 2, 2, linear_cap(1e-16)), 100e3, L, None, 2, 400e-9)
    worst = 0.0
    for i0 in (1.5 * i_min, 3 * i_min):
        y, tr, w = _half_cycle(cvc, math.radians(60), -i0, 0.0, 1e-10, record=True)
        t = w["t"] - w["t"][0]
        sel = (t > 0) & (t < 0.9 * tr[0].t_complete)
        u_cf = e2 + (-V - e2) * np.cos(w0 * t[sel]) + z0 * i0 * np.sin(w0 * t[sel])
        worst = max(worst, float(np.max(np.abs(w["u1"][sel] - u_cf))) / V)

    def completes(i0):
        _, tr, _ = _half_cycle(cvc, math.radians(60), -i0, 0.0, 1e-10)
        return tr[0].t_complete is not None
    lo, hi = 0.5 * i_min, 2 * i_min
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        lo, hi = (lo, mid) if completes(mid) else (mid, hi)
    r = {"closed_form": "u(t) - e = (V - e) cos(w0 t) - Z0 I0 sin(w0 t); I_min = sqrt(4 C V e / L)",
         "case": "C = 150 pF per device, L = 35 uH, V = 800 V, other bridge held at 800 V (referred), dead time 400 ns",
         "max_voltage_error_over_bus": worst, "voltage_tolerance": 1e-4,
         "i_min_closed_form_A": i_min, "i_min_model_A": 0.5 * (lo + hi),
         "i_min_relative_difference": abs(0.5 * (lo + hi) - i_min) / i_min, "i_min_tolerance": 1e-3}
    r["pass"] = r["max_voltage_error_over_bus"] < 1e-4 and r["i_min_relative_difference"] < 1e-3
    res["resonant_transition_constant_capacitance"] = r

    # 3. Level 2 circuit of aipe-electrical (linear capacitance, written by that tool) against criterion C
    if with_circuit and shutil.which("ngspice"):
        res["level2_circuit_linear_capacitance"] = level2_anchor(out)
    else:
        res["level2_circuit_linear_capacitance"] = {"status": "skipped", "reason": "ngspice not found or subset run"}
    jdump(out / "anchors.json", res)
    return res


def level2_anchor(out: Path, phis=(22.5, 10.0, 8.0, 5.0)):
    """Run aipe-electrical's own Level 2 netlist with a stiff port 2 and read v_ds just before conduction."""
    import h5py
    import yaml
    work = out / "level2_anchor"
    work.mkdir(exist_ok=True)
    spec = {
        "name": "topic002-level2-anchor", "level": 2, "v1": 800.0, "v2": 400.0, "f_sw": 100e3, "n_ratio": 2.0,
        "l_ext": 33e-6, "l_lk_p": 2e-6, "l_lk_s": 0.0, "l_m": 1e-3, "r_series_p": 0.02, "r_series_s": 0.005,
        "dead_time": 200e-9,
        "switch": {"r_on": 0.0587, "r_off": 1e7, "c_oss": 187e-12, "c_oss_esr": 1.0, "d_is": 1e-12, "d_n": 4.0,
                   "d_rs": 0.117, "d_cjo": 0.0, "gate_voltage": 15.0, "gate_rise_fall": 20e-9},
        "port1": {"type": "voltage_source"}, "port2": {"type": "voltage_source"},
        "sim": {"cycles": 40, "output_from_cycle": 0, "max_step_fraction": 4000, "method": "gear", "maxord": 2,
                "reltol": 1e-4, "abstol": 1e-8, "vntol": 1e-5, "chgtol": 1e-14, "use_initial_conditions": True,
                "timeout_s": 600},
    }
    z = linear_cap(187e-12)
    cv = Converter(Bridge(800, 1, z), Bridge(400, 2, z), 100e3, 35e-6, 1e-3, 2, 200e-9)
    rows = []
    for phi in phis:
        for frac in (4000, 8000):
            spec["phi_deg"] = phi
            spec["sim"]["max_step_fraction"] = frac
            sp = work / f"spec_{phi:g}_{frac}.yaml"
            sp.write_text(yaml.safe_dump(spec))
            rd = work / f"run_{phi:g}_{frac}"
            subprocess.run([sys.executable, "-c", an._CLI.format("aipe_electrical.interfaces.cli"), "dab-sim", "run",
                            "--spec", str(sp), "--out", str(rd), "--analytic-start"], check=True, capture_output=True)
            with h5py.File(rd / "waveforms.h5") as f:
                t = f["time"][:]
                v = {}
                for sw in ("S1", "S5"):
                    g = f["channels"][f"g_{sw}"][:]
                    k = np.where((g[1:] >= 7.5) & (g[:-1] < 7.5))[0][-1]     # last gate rise through 7.5 V
                    w = (t >= t[k] - 30e-9) & (t <= t[k])
                    v[sw] = float(np.max(f["channels"][f"v_ds_{sw}"][:][w]))  # value just before the channel conducts
            summ = json.loads((rd / "summary.json").read_text())
            tool_reading = {sw["id"]: sw["v_ds_before_turn_on"]["values_V"][-1] for sw in summ["switches"] if sw["id"] in ("S1", "S5")}
            rows.append({"phi_deg": phi, "max_step_fraction": frac, "vds_S1_V": v["S1"], "vds_S5_V": v["S5"],
                         "tool_summary_v_ds_before_turn_on_S1_V": tool_reading["S1"],
                         "tool_summary_v_ds_before_turn_on_S5_V": tool_reading["S5"]})
            shutil.rmtree(rd)
        s = solve(cv, math.radians(phi))
        rows[-1].update({"model_vres1_V": s.tr1.v_res, "model_vres2_V": s.tr2.v_res})
        rows[-2].update({"model_vres1_V": s.tr1.v_res, "model_vres2_V": s.tr2.v_res})
    fine = [r for r in rows if r["max_step_fraction"] == 8000]
    coarse = [r for r in rows if r["max_step_fraction"] == 4000]
    d1 = max(abs(r["vds_S1_V"] - r["model_vres1_V"]) for r in fine) / 800
    d2 = max(abs(r["vds_S5_V"] - r["model_vres2_V"]) for r in fine) / 400
    step = max(max(abs(a["vds_S1_V"] - b["vds_S1_V"]) / 800, abs(a["vds_S5_V"] - b["vds_S5_V"]) / 400) for a, b in zip(fine, coarse))
    shutil.rmtree(work)
    return {"status": "run", "circuit": "aipe-electrical v0.6.0 dab-sim Level 2, linear 187 pF per device, L_m 1 mH, "
            "stiff ports, losses as in the reference Level 2 spec; ngspice",
            "reading": "largest v_ds of the incoming device in the 30 ns before its gate crosses 7.5 V, i.e. the value "
                       "just before the channel conducts (the gate ramp of that circuit is 20 ns long); the tool's own "
                       "summary value is sampled at the 7.5 V crossing, after conduction has begun, and is listed for "
                       "comparison",
            "rows": rows, "max_difference_over_bus_bridge1": d1, "max_difference_over_bus_bridge2": d2,
            "time_step_halving_max_change_over_bus": step, "tolerance": 0.05, "pass": d1 < 0.05 and d2 < 0.05}


# ---------------------------------------------------------------------------- metrics on a plane

def plane_metrics(cfg: dict, arr: np.ndarray, v2s, powers) -> dict:
    """Boundary power per bridge and voltage, and soft-switched fraction of the forward plane, criterion C."""
    c = {**an.BASE, **cfg}
    b1, b2, soft = [], [], []
    for k, v2 in enumerate(v2s):
        p, f1, f2 = an.forward_curves(arr[k], c["v1"])
        b1.append(an.boundary_power(p, f1))
        b2.append(an.boundary_power(p, f2))
        soft.append((an.frac_at_power(p, f1, powers) <= an.ZVS_FRACTION) & (an.frac_at_power(p, f2, powers) <= an.ZVS_FRACTION))
    soft = np.array(soft)
    return {"v2": list(map(float, v2s)), "boundary1_W": b1, "boundary2_W": b2,
            "soft_fraction_percent": 100.0 * float(soft.mean()), "soft": soft}


def ab_plane(cfg: dict, v2s, powers) -> dict:
    keys = ("A1", "A2", "B1_1", "B1_2", "B2_1", "B2_2")
    grid = {k: np.zeros((len(v2s), len(powers)), bool) for k in keys}
    for a, v2 in enumerate(v2s):
        for b, p in enumerate(powers):
            v = an.criteria_ab(cfg, float(v2), float(p))
            for k in keys:
                grid[k][a, b] = v[k]
    out = {"soft_fraction_percent": {
        "A": 100.0 * float((grid["A1"] & grid["A2"]).mean()),
        "B1": 100.0 * float((grid["B1_1"] & grid["B1_2"]).mean()),
        "B2": 100.0 * float((grid["B2_1"] & grid["B2_2"]).mean())}}
    fine = np.arange(100.0, an.P_RATED + 1, 25.0)
    out["boundaries"] = [dict(v2=float(v2), **an.ab_boundaries(cfg, float(v2), fine)) for v2 in v2s]
    return out


def phi_for_power(cv: Converter, power: float) -> float:
    f = lambda deg: solve(cv, math.radians(deg)).p_link - power
    lo, hi = -20.0, 45.0
    return brentq(f, lo, hi, xtol=1e-4)


# ---------------------------------------------------------------------------- main stages

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--subset", action="store_true")
    ap.add_argument("--no-circuit", action="store_true", help="skip the parts that need ngspice")
    ap.add_argument("--skip-review-sim", action="store_true", help="do not rerun the checker's circuit simulation")
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    out = RESULTS / "subset" if args.subset else RESULTS
    out.mkdir(parents=True, exist_ok=True)
    t_start = time.time()
    with_circuit = not args.no_circuit and shutil.which("ngspice") is not None

    an.caps()
    log("anchors")
    anc = anchors(out, with_circuit and not args.subset)
    if not (anc["analytical_rated_point"]["pass"] and anc["resonant_transition_constant_capacitance"]["pass"]):
        raise SystemExit("sanity anchor failed; no claim is computed")

    if args.subset:
        v2s = np.array([350.0, 400.0, 450.0]); phis = np.arange(-12.0, 30.01, 1.0); powers = np.arange(500.0, 10001.0, 500.0)
        v2s_sens = v2s
    else:
        v2s = np.arange(350.0, 450.01, 5.0); phis = np.arange(-34.0, 34.01, 0.25); powers = np.arange(100.0, 10001.0, 100.0)
        v2s_sens = np.arange(350.0, 450.01, 10.0)
    phis_fwd = phis[phis >= -12.0]
    phis_sens = phis_fwd if args.subset else np.arange(-16.0, 45.01, 0.5)

    pool = Pool(args.jobs)
    log("baseline plane, criterion C")
    base = an.plane({}, v2s, phis, pool)
    an.write_plane(out / "plane_baseline.csv", base)
    mC = plane_metrics({}, base, v2s, powers)
    log("criteria A and B on the same grid")
    mAB = ab_plane({}, v2s, powers)
    with (out / "boundaries.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["v2_V", "A_bridge1_W", "A_bridge2_W", "B1_bridge1_W", "B1_bridge2_W", "B2_bridge1_W", "B2_bridge2_W",
                    "C_bridge1_W", "C_bridge2_W"])
        for k, v2 in enumerate(v2s):
            b = mAB["boundaries"][k]
            w.writerow([v2] + [f"{x:.6g}" for x in (b["A1"], b["A2"], b["B1_1"], b["B1_2"], b["B2_1"], b["B2_2"],
                                                    mC["boundary1_W"][k], mC["boundary2_W"][k])])
    # reverse direction, criterion C, by mirror of the sweep
    rev = {"v2": list(map(float, v2s)), "boundary1_W": [], "boundary2_W": []}
    for k in range(len(v2s)):
        row = base[k][::-1]
        p = -an.col(row, "p_link")
        rev["boundary1_W"].append(an.boundary_power(p, an.col(row, "vres1") / 800.0))
        rev["boundary2_W"].append(an.boundary_power(p, an.col(row, "vres2") / v2s[k]))
    fractions = {"plane": "port power 100 W to 10 kW (step %g W) x port-2 voltage %g to %g V (step %g V), forward"
                 % (powers[1] - powers[0], v2s[0], v2s[-1], v2s[1] - v2s[0]),
                 "all_eight_soft_percent": {**mAB["soft_fraction_percent"], "C": mC["soft_fraction_percent"]},
                 "reverse_direction_boundaries_C": rev}
    jdump(out / "plane_fraction.json", fractions)
    np.savez_compressed(out / "soft_map_C.npz", soft=mC["soft"], v2=v2s, power=powers)

    # prediction on the pre-registered confirmation grid, and integrator tolerance (time step) study
    log("confirmation grid prediction and integrator tolerance")
    grid_rows, worst = [], 0.0
    for v2, phi in (GRID if not args.subset else GRID[::9]):
        cv = an.converter(v2=v2)
        s = solve(cv, math.radians(phi))
        s2 = solve(cv, math.radians(phi), rtol=1e-11)
        d = max(abs(s.tr1.v_res - s2.tr1.v_res) / 800.0, abs(s.tr2.v_res - s2.tr2.v_res) / v2)
        worst = max(worst, d)
        grid_rows.append([v2, phi, s.p_link, s.tr1.v_res, s.tr2.v_res, s.tr1.i_out, s.tr2.i_out,
                          int(s.tr1.diode_conducting), int(s.tr2.diode_conducting), s2.tr1.v_res, s2.tr2.v_res, s2.p_link])
    with (out / "grid_prediction.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["v2_V", "phi_cmd_deg", "p_link_W", "vds_on_bridge1_V", "vds_on_bridge2_V", "i_on_bridge1_A",
                    "i_on_bridge2_A", "diode1", "diode2", "vds_on_bridge1_tight_V", "vds_on_bridge2_tight_V", "p_link_tight_W"])
        for r in grid_rows:
            w.writerow([f"{x:.9g}" for x in r])
    tight = an.plane({}, [400.0], phis_fwd, None)   # default tolerance, for the boundary comparison below
    conv = {"integrator": "scipy RK45, relative tolerance 1e-9 (default) against 1e-11",
            "max_change_of_vds_at_turn_on_over_bus": worst, "tolerance": 0.01}
    # boundary at 400 V with a loose tolerance against the default
    def boundary_with(rtol):
        cv = an.converter()
        rows, guess = [], None
        for deg in phis_fwd:
            s = solve(cv, math.radians(float(deg)), rtol=rtol, guess=guess); guess = (s.i0, s.im0)
            rows.append((s.p_link, s.tr1.v_res / 800.0, s.tr2.v_res / 400.0))
        r = np.array(rows)
        return an.boundary_power(r[:, 0], r[:, 1]), an.boundary_power(r[:, 0], r[:, 2])
    bl, bd = boundary_with(1e-7), boundary_with(1e-9)
    conv.update({"boundary_400V_bridge1_W": {"rtol_1e-7": bl[0], "rtol_1e-9": bd[0]},
                 "boundary_400V_bridge2_W": {"rtol_1e-7": bl[1], "rtol_1e-9": bd[1]},
                 "boundary_change_W": max(abs(bl[0] - bd[0]), abs(bl[1] - bd[1])), "boundary_tolerance_W": 50.0})
    # phase-grid resolution: boundary from every second phase value
    p, f1, f2 = an.forward_curves(tight[0], 800.0)
    conv["boundary_400V_bridge1_half_phase_grid_W"] = an.boundary_power(p[::2], f1[::2])
    conv["boundary_400V_bridge1_full_phase_grid_W"] = an.boundary_power(p, f1)
    conv["pass"] = worst < 0.01 and conv["boundary_change_W"] < 50.0
    jdump(out / "convergence.json", conv)

    # sensitivities
    log("sensitivities")
    sens = [("baseline", {})]
    if args.subset:
        sens += [("dead_time_ns=100", {"td": 100e-9}), ("series_inductance_uH=25", {"L": 25e-6})]
    else:
        sens += [(f"dead_time_ns={x}", {"td": x * 1e-9}) for x in (50, 75, 100, 125, 150, 300, 400)]
        sens += [(f"series_inductance_uH={x}", {"L": x * 1e-6}) for x in (25, 30, 40, 50)]
        sens += [(f"turns_ratio={x}", {"n": x}) for x in (1.8, 1.9, 2.1, 2.2)]
        sens += [("magnetising=none", {"lm": None}), ("magnetising_mH=1.0_side=2", {"lm": 1e-3}),
                 ("magnetising_mH=5.18_side=1", {"lm_side": 1}), ("magnetising_mH=1.0_side=1", {"lm": 1e-3, "lm_side": 1})]
        sens += [(f"node_capacitance_pF={x}", {"c_node": x * 1e-12}) for x in (50, 100, 200)]
        sens += [("port1_voltage_V=700", {"v1": 700.0})]
        sens += [("dead_time_ns=100_and_magnetising_mH=1.0_side=1", {"td": 100e-9, "lm": 1e-3, "lm_side": 1})]
    unc = [] if args.subset else [
        ("charge=-20%", {"qscale": 0.8}), ("charge=+20%", {"qscale": 1.2}),
        ("dead_time=-20ns", {"td": 180e-9}), ("dead_time=+20ns", {"td": 220e-9}),
        ("inductance=-5%", {"L": 35e-6 * 0.95}), ("inductance=+5%", {"L": 35e-6 * 1.05}),
        ("stray=100pF", {"c_node": 100e-12}),
        ("corner_low", {"qscale": 0.8, "td": 180e-9, "L": 35e-6 * 0.95}),
        ("corner_high", {"qscale": 1.2, "td": 220e-9, "L": 35e-6 * 1.05, "c_node": 100e-12}),
        ("corner_mixed_a", {"qscale": 1.2, "td": 180e-9, "L": 35e-6 * 0.95, "c_node": 100e-12}),
        ("corner_mixed_b", {"qscale": 0.8, "td": 220e-9, "L": 35e-6 * 1.05}),
        ("corner_mixed_c", {"qscale": 0.8, "td": 220e-9, "L": 35e-6 * 0.95}),
        ("corner_mixed_d", {"qscale": 1.2, "td": 180e-9, "L": 35e-6 * 1.05, "c_node": 100e-12}),
    ] + [(f"form={f}", {"form": f}) for f in FORMS if f != NOMINAL_FORM]
    sens_rows, by_name = [], {}
    for name, cfg in sens + unc:
        arr = an.plane(cfg, v2s_sens, phis_sens, pool)
        m = plane_metrics(cfg, arr, v2s_sens, powers)
        k400 = list(v2s_sens).index(400.0)
        k350, k450 = 0, len(v2s_sens) - 1
        c = {**an.BASE, **cfg}
        rated_ok = all(np.max(an.col(arr[k], "p_link")) >= an.P_RATED for k in range(len(v2s_sens)))
        row = {"name": name, "kind": "sensitivity" if (name, cfg) in sens else "uncertainty",
               "boundary1_350V_W": m["boundary1_W"][k350], "boundary1_400V_W": m["boundary1_W"][k400],
               "boundary1_450V_W": m["boundary1_W"][k450],
               "boundary2_350V_W": m["boundary2_W"][k350], "boundary2_400V_W": m["boundary2_W"][k400],
               "boundary2_450V_W": m["boundary2_W"][k450],
               "soft_fraction_percent": m["soft_fraction_percent"], "rated_power_reached": rated_ok}
        sens_rows.append(row); by_name[name] = row
        log(f"  {name}: b1@400 {row['boundary1_400V_W']:.0f} W, b2@400 {row['boundary2_400V_W']:.0f} W, soft {row['soft_fraction_percent']:.1f} %")
    with (out / "sensitivities.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sens_rows[0].keys()))
        w.writeheader()
        for r in sens_rows:
            w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})
    if unc:
        names = ["baseline"] + [n for n, _ in unc]
        band = {}
        for key in ("boundary1_350V_W", "boundary1_400V_W", "boundary1_450V_W", "boundary2_350V_W",
                    "boundary2_400V_W", "boundary2_450V_W", "soft_fraction_percent"):
            vals = {n: by_name[n][key] for n in names}
            lo_n = min(vals, key=vals.get); hi_n = max(vals, key=vals.get)
            band[key] = {"baseline": vals["baseline"], "low": vals[lo_n], "high": vals[hi_n],
                         "low_at": lo_n, "high_at": hi_n,
                         "largest_single_factor": max((n for n in names if not n.startswith("corner") and n != "baseline"),
                                                      key=lambda n: abs(vals[n] - vals["baseline"]) if math.isfinite(vals[n]) else 1e99)}
        jdump(out / "uncertainty.json", {"method": "one factor at a time and six combined corners; band is the "
              "envelope of all runs", "factors": [n for n, _ in unc], "band": band,
              "note": "sensitivity grid: port-2 voltage step 10 V, commanded phase shift step 0.5 degree; the baseline here is on that grid"})

    # loss consequence
    log("loss consequence")
    eff_rows = []
    pts = [(v2, p) for v2 in (350.0, 400.0, 450.0) for p in ((1000.0, 5000.0) if args.subset else
                                                              (500.0, 1000.0, 2000.0, 3000.0, 4000.0, 5000.0, 7500.0, 10000.0))]
    for v2, p in pts:
        cv = an.converter(v2=v2)
        phi = phi_for_power(cv, p)
        s = solve(cv, math.radians(phi))
        tl = an.tool_losses(v2, p)
        # transformer loss of the reference design's recorded magnetics result (19.1 W core, 15.9 W copper at
        # 13.68 A rms), copper scaled with the square of the series current; the series inductor has no design
        mag = 19.1 + 15.9 * (s.i_rms / 13.6775) ** 2
        tool_hard1 = "turn_on:hard" in tl["bridge1_events"]; tool_hard2 = "turn_on:hard" in tl["bridge2_events"]
        add1 = 0.0 if tool_hard1 else s.p_hard1
        add2 = 0.0 if tool_hard2 else s.p_hard2
        loss_tool = tl["switch_loss_total_W"] + mag
        eff_tool = p / (p + loss_tool)
        eff_c = p / (p + loss_tool + add1 + add2)
        eff_rows.append({"v2_V": v2, "power_W": p, "phi_cmd_deg": phi, "vds_on_bridge1_V": s.tr1.v_res,
                         "vds_on_bridge2_V": s.tr2.v_res, "diode1": int(s.tr1.diode_conducting), "diode2": int(s.tr2.diode_conducting),
                         "turn_on_loss_balance_bridge1_W": s.p_hard1, "turn_on_loss_balance_bridge2_W": s.p_hard2,
                         "tool_marks_turn_on_hard_bridge1": int(tool_hard1), "tool_marks_turn_on_hard_bridge2": int(tool_hard2),
                         "tool_turn_on_loss_bridge1_W": tl["bridge1_turn_on_W"], "tool_turn_on_loss_bridge2_W": tl["bridge2_turn_on_W"],
                         "tool_switch_loss_W": tl["switch_loss_total_W"], "transformer_loss_W": mag,
                         "added_turn_on_loss_W": add1 + add2, "efficiency_tool_percent": 100 * eff_tool,
                         "efficiency_with_turn_on_percent": 100 * eff_c, "efficiency_change_pp": 100 * (eff_c - eff_tool),
                         "A_says_all_soft": int(not tool_hard1 and not tool_hard2),
                         "tool_evaluation_complete": int(tl["tool_evaluation_complete"]),
                         "tool_extrapolated": int(tl["tool_extrapolated_beyond_model_envelope"])})
    with (out / "efficiency.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(eff_rows[0].keys()))
        w.writeheader()
        for r in eff_rows:
            w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})

    # the same loss points with a 100 ns dead time (design consequence)
    if not args.subset:
        alt = []
        for v2, p in pts:
            cv = an.converter(v2=v2, td=100e-9)
            s = solve(cv, math.radians(phi_for_power(cv, p)))
            alt.append({"v2_V": v2, "power_W": p, "dead_time_ns": 100, "vds_on_bridge1_V": s.tr1.v_res, "vds_on_bridge2_V": s.tr2.v_res,
                        "turn_on_loss_balance_bridge1_W": s.p_hard1, "turn_on_loss_balance_bridge2_W": s.p_hard2})
        with (out / "efficiency_dead_time_100ns.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(alt[0].keys())); w.writeheader()
            for r in alt:
                w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})

    # waveforms for the figure: the leading bridge at 400 V, three commanded phase shifts
    wav = {}
    for phi in (6.0, 10.0, 15.0):
        s = solve(an.converter(), math.radians(phi), record=True)
        t = s.wave["t"]; sel = (t > -150e-9) & (t < 450e-9)
        wav[f"{phi:g}"] = {"p_link_W": s.p_link, "t_ns": (t[sel] * 1e9).round(3).tolist(), "i_A": s.wave["i"][sel].round(4).tolist(),
                           "u1_V": s.wave["u1"][sel].round(2).tolist(), "u2_V": s.wave["u2"][sel].round(2).tolist()}
    jdump(out / "waveform_examples.json", {"v2_V": 400.0, "note": "t = 0 is the ideal switching instant of bridge 1; "
          "its outgoing devices are gated off at -100 ns and its incoming devices on at +100 ns", "phi_cmd_deg": wav})

    # external anchor: the published 10 kW design's statement
    if not args.subset:
        log("external anchor")
        ext = {"statement": "the fact sheet of the published design (AIPE-Workflows v0.5.1, examples/dab-10kw/references/"
               "tida-010054-fact-sheet.md) states that at 800 V, 450 V and 6.5 A the port-2 bridge hard-switches under "
               "single phase shift; a statement by its publisher, not a measurement of AIPE",
               "parameters": "turns ratio 1.6, 35 uH, 200 ns, magnetising inductance 720 uH (placement not stated), 100 kHz",
               "capacitance": "the database holds no capacitance scalars for the published design's port-2 device, so "
                              "the capacitances of the AIPE design's devices are used, scaled by 0.5, 1 and 2",
               "power_W": 450 * 6.5, "cases": []}
        from aipe_electrical.topologies.dab import sps
        for lm, side in ((None, 2), (720e-6, 2), (720e-6, 1)):
            for qs in (0.5, 1.0, 2.0):
                cv = an.converter(v2=450.0, n=1.6, lm=lm, lm_side=side, qscale=qs)
                phi = phi_for_power(cv, 450 * 6.5)
                s = solve(cv, math.radians(phi))
                kw = dict(v1=800, v2=450, turns_ratio_np_ns=1.6, f_sw=100e3, l_series_total=35e-6)
                op = sps.SpsOperatingPoint(phi_rad=sps.phase_shift_for_power(p=450 * 6.5, **kw),
                                           **kw, **({"l_magnetising": lm} if lm and side == 2 else {}))
                sc = sps.switching_currents(op)
                ext["cases"].append({"magnetising_H": lm, "magnetising_side": side if lm else None, "charge_scale": qs,
                                     "phi_cmd_deg": phi, "vds_on_bridge2_V": s.tr2.v_res, "vds_on_bridge2_over_bus": s.tr2.v_res / 450,
                                     "diode_conducting_at_turn_on": s.tr2.diode_conducting,
                                     "vds_on_bridge1_V": s.tr1.v_res,
                                     "criterion_C_says_bridge2_hard": s.tr2.v_res / 450 > an.ZVS_FRACTION,
                                     "criterion_A_says_bridge2_hard": not sc.secondary_zvs_current_direction_ok})
        ext["agrees_with_statement_in_cases"] = sum(c["criterion_C_says_bridge2_hard"] for c in ext["cases"])
        ext["cases_total"] = len(ext["cases"])
        jdump(out / "external_anchor.json", ext)
    pool.close()

    # checker's independent circuit simulation and the comparison
    review_runner = TOPIC / "review" / "sim" / "run_grid.py"
    if with_circuit and review_runner.exists() and not args.skip_review_sim:
        log("checker's circuit simulation")
        cmd = [sys.executable, str(review_runner)] + (["--subset"] if args.subset else [])
        r = subprocess.run(cmd, cwd=TOPIC, capture_output=True, text=True)
        (out / "run_log_circuit.txt").write_text(r.stdout[-20000:] + "\n--- stderr ---\n" + r.stderr[-5000:])
    if not args.subset:
        log("hardware-stage predictions with bands")
        import hardware_predictions
        hardware_predictions.main(args.jobs)
        import compare
        compare.main()
        import figures
        figures.main()
        import website
        website.main()
        environment(out, t_start)
        checksums(out)
    log(f"done in {time.time() - t_start:.0f} s")


def environment(out: Path, t_start: float):
    import aipe_devices
    import aipe_electrical
    import matplotlib
    import scipy
    ng = None
    if shutil.which("ngspice"):
        ng = subprocess.run(["ngspice", "--version"], capture_output=True, text=True).stdout.strip().splitlines()[1].strip()
    jdump(out / "environment.json", {
        "python": platform.python_version(), "platform": platform.platform(),
        "numpy": np.__version__, "scipy": scipy.__version__, "matplotlib": matplotlib.__version__,
        "aipe_electrical": aipe_electrical.__version__, "aipe_devices": getattr(aipe_devices, "__version__", "3.6.0"),
        "ngspice": ng, "runtime_s": round(time.time() - t_start),
        "command": "python src/run_all.py"})


def checksums(out: Path):
    lines = []
    for p in sorted(out.glob("*")):
        if p.is_file() and p.name != "SHA256SUMS":
            lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}")
    (out / "SHA256SUMS").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
