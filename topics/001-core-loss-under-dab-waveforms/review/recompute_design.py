"""C8 of the checker's recomputation: design-tool runs and an independent
estimate of the design with the measured loss table.  Called by recompute.py.

(a) runs the design tool's public API with the published inputs (waveforms
    synthesised inside the tool, kind "sps"; the builder used a Component
    Stress document instead) at 100 degC and at 90 degC.
(b) does NOT patch the tool.  For every E 70/33/32 P-S-P candidate of the
    90 degC run it takes B = V1 / (4 f N1 Ae), reads the measured loss density
    of the zero-bias 50 % triangle at that B and 100 kHz from the table
    (per-frequency quadratic in ln B, then linear in ln f; linear in T between
    set points, clamped at 90 degC), multiplies by Ve and adds the tool's
    copper loss of that candidate.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

RECORD: Path | None = None  # set by recompute.py from --record
SPS = {"kind": "sps", "sps": {"power": {"value": 10, "unit": "kW"},
                              "primary_voltage": {"value": 800, "unit": "V"},
                              "secondary_voltage": {"value": 400, "unit": "V"},
                              "series_inductance": {"value": 35, "unit": "uH"}}}


def run_tool(temp_K: float) -> dict:
    from aipe_magnetics_design import api
    inp = dict(json.loads(RECORD.read_text())["inputs"])
    inp["waveforms"] = SPS
    inp["temperature"] = {"value": temp_K, "unit": "K"}
    res = api.design_transformer_from_waveforms(**inp)
    if not isinstance(res, dict):
        res = res.to_dict() if hasattr(res, "to_dict") else res.model_dump()
    return res


def summary(c: dict) -> dict:
    th = c.get("thermal") or {}
    return dict(id=c["id"], core=c["core_name"], n1=c["turns"]["primary"], n2=c["turns"]["secondary"],
                arrangement=c["arrangement"], B=c["flux_density_peak_T"],
                loss_density=c["loss_density_W_per_m3"], core_W=c["core_loss_W"],
                copper_W=c["copper_loss_W"], total_W=c["total_loss_W"], rise_K=c["temperature_rise_K"],
                core_node_K=(th.get("temperatures_K") or {}).get("core"),
                core_hotspot_K=th.get("hotspot_core_K"),
                losses_at_estimated=th.get("losses_at_estimated_temperatures"))


def measured_at(d, f0, b0, T_degC, interp):
    """Measured loss density (zero-bias 50 % triangle); linear in T between
    the set points, clamped to [25, 90] degC.  Returns (value, clamped)."""
    temps = [25, 50, 70, 90]
    clamped = T_degC > 90 or T_degC < 25
    T = min(max(T_degC, 25), 90)
    s = d[d.tri50 & d.zero]
    vals = {t: interp(s[s.Tc == t], f0=f0, b0=b0)[0] for t in temps}
    return float(np.interp(T, temps, [vals[t] for t in temps])), clamped, vals


def run(d, Ve, Ae, scratch, log, interp_perfreq, interp_griddata) -> dict:
    log("\n== C8: design consequence ==")
    out = {}
    runs = {}
    for label, TK in (("100degC", 373.15), ("90degC", 363.15)):
        r = run_tool(TK)
        (Path(scratch) / f"design_{label}.json").write_text(json.dumps(r, indent=1, default=str))
        cands = [summary(c) for c in r["data"]["candidates"]]
        feas = [c["feasible"] for c in r["data"]["candidates"]]
        runs[label] = cands
        sel = cands[0]
        out[f"tool_{label}"] = dict(selected=sel, counts=r["data"]["candidate_counts"],
                                    ranking=[(c["core"], c["n1"], c["n2"], c["arrangement"], round(c["total_W"], 3))
                                             for c in cands])
        log(f"  (a) tool at {label}: {sel['core']} {sel['n1']}:{sel['n2']} {sel['arrangement']} "
            f"B={sel['B']:.4f} T core {sel['core_W']:.2f} W copper {sel['copper_W']:.2f} W total {sel['total_W']:.2f} W "
            f"rise {sel['rise_K']:.1f} K (core node {sel['core_node_K']-273.15:.1f} degC; all listed feasible: {all(feas)})")
        for c in cands[:6]:
            log(f"        {c['core']:11s} {c['n1']}:{c['n2']} {c['arrangement']:5s} core {c['core_W']:.2f} copper "
                f"{c['copper_W']:.2f} total {c['total_W']:.2f} rise {c['rise_K']:.1f}")

    # (b) independent estimate on the E 70/33/32 P-S-P candidates of the 90 degC run
    log("  (b) measured-table estimate, P-S-P candidates of the 90 degC run:")
    est = []
    for c in runs["90degC"]:
        if c["arrangement"] != "P-S-P":
            continue
        e70 = c["core"] == "E 70/33/32"
        # E 70/33/32: B from Faraday with Ae of the core data and Ve of the core data;
        # other cores: B and Ve as the tool reports them for the candidate
        b = 800.0 / (4 * 1e5 * c["n1"] * Ae) if e70 else c["B"]
        Ve_c = Ve if e70 else c["core_W"] / c["loss_density"]
        # cores without the thermal network report no core node: 90 degC is used
        # for them in all three columns (flagged by no_core_node)
        no_node = c["core_node_K"] is None or c["core_hotspot_K"] is None
        t_core = 90.0 if no_node else c["core_node_K"] - 273.15
        t_hot = 90.0 if no_node else c["core_hotspot_K"] - 273.15
        p90, _, _ = measured_at(d, 1e5, b, 90.0, interp_perfreq)
        pT, clamped, vals = measured_at(d, 1e5, b, t_core, interp_perfreq)
        pH, _, _ = measured_at(d, 1e5, b, t_hot, interp_perfreq)
        g90 = interp_griddata(d[d.tri50 & d.zero & (d.Tc == 90)], f0=1e5, b0=b)
        row = dict(core=c["core"], n1=c["n1"], n2=c["n2"], B=b, B_tool=c["B"], tool_core_W=c["core_W"], copper_W=c["copper_W"],
                   tool_total_W=c["total_W"], core_node_degC=t_core, core_hotspot_degC=t_hot,
                   meas_core_W_at_90=p90 * Ve_c, meas_core_W_at_90_griddata=g90 * Ve_c,
                   meas_core_W_at_core_node=pT * Ve_c, meas_core_W_at_core_hotspot=pH * Ve_c,
                   total_meas_at_90=p90 * Ve_c + c["copper_W"],
                   total_meas_at_core_node=pT * Ve_c + c["copper_W"],
                   total_meas_at_core_hotspot=pH * Ve_c + c["copper_W"],
                   tool_core_at_estimated_T=(c["losses_at_estimated"] or {}).get("core_W"),
                   covered=bool(np.isfinite(pT) and np.isfinite(p90)), no_core_node=no_node)
        est.append(row)
        log(f"      {c['core']} {c['n1']}:{c['n2']} B={b:.4f} T | tool core {c['core_W']:.2f} total {c['total_W']:.2f} | measured core: "
            f"at 90 degC {p90*Ve_c:.2f} (griddata {g90*Ve_c:.2f}), at core node {t_core:.1f} degC {pT*Ve_c:.2f}, "
            f"at core hot spot {t_hot:.1f} degC {pH*Ve_c:.2f} W | total with tool copper: "
            f"{p90*Ve_c+c['copper_W']:.2f} / {pT*Ve_c+c['copper_W']:.2f} / {pH*Ve_c+c['copper_W']:.2f} W")
    out["estimate"] = est
    ok = [r for r in est if r["covered"]]
    for key in ("total_meas_at_90", "total_meas_at_core_node", "total_meas_at_core_hotspot"):
        pool = ok if key == "total_meas_at_90" else [r for r in ok if not r["no_core_node"]]
        best = min(pool, key=lambda r: r[key])
        out[f"best_by_{key}"] = [best["n1"], best["n2"], best[key]]
        out[f"best_by_{key}"].insert(0, best["core"])
        log(f"      lowest {key}: {best['core']} {best['n1']}:{best['n2']} ({best[key]:.2f} W)")
    sel = out["tool_90degC"]["selected"]
    mine = next(r for r in est if r["n1"] == sel["n1"] and r["core"] == sel["core"])
    for key in ("total_meas_at_90", "total_meas_at_core_node", "total_meas_at_core_hotspot"):
        log(f"      selected {sel['n1']}:{sel['n2']}: {key} = {mine[key]:.2f} W, change against tool total "
            f"{100*(mine[key]/sel['total_W']-1):+.2f} %")
    # diagnostic: the builder's described plane fit at the selected candidate's B, 90 degC
    import recompute as _rc
    s90 = d[d.tri50 & d.zero & (d.Tc == 90)]
    pl = _rc.interp_plane(s90, f0=1e5, b0=mine["B"])[0]
    out["diagnostic_plane_fit_selected_90degC_W"] = pl * Ve
    out["selected_tool_core_at_estimated_T_W"] = mine["tool_core_at_estimated_T"]
    log(f"      diagnostic: plane fit (builder's described interpolation) at B={mine['B']:.4f} T, 90 degC: {pl*Ve:.2f} W; "
        f"tool core loss at its own estimated temperatures: {mine['tool_core_at_estimated_T']:.2f} W "
        f"(measured table at the core node temperature: {mine['meas_core_W_at_core_node']:.2f} W)")
    # crude sensitivity of the hot-spot rise to loss: same candidate in the two tool runs
    try:
        # E 70/33/32 20:10 P-S-P appears in both tool runs
        a = next(c for c in runs["100degC"] if c["core"] == "E 70/33/32" and c["n1"] == 20 and c["arrangement"] == "P-S-P")
        b_ = next(c for c in runs["90degC"] if c["id"] == a["id"])
        ea, eb = a["losses_at_estimated"], b_["losses_at_estimated"]
        out["rise_sensitivity"] = dict(candidate=a["id"], rise_100=a["rise_K"], rise_90=b_["rise_K"],
                                       est_total_100=ea["total_W"], est_total_90=eb["total_W"],
                                       est_core_100=ea["core_W"], est_core_90=eb["core_W"],
                                       mean_rise_per_W=sel["rise_K"] / sel["losses_at_estimated"]["total_W"])
        log(f"      E 70/33/32 20:10 in both tool runs: losses at estimated temperatures core {ea['core_W']:.2f} / {eb['core_W']:.2f} W, "
            f"total {ea['total_W']:.2f} / {eb['total_W']:.2f} W, rise {a['rise_K']:.2f} / {b_['rise_K']:.2f} K; selected design: "
            f"{sel['rise_K']:.1f} K at {sel['losses_at_estimated']['total_W']:.2f} W = {sel['rise_K']/sel['losses_at_estimated']['total_W']:.2f} K/W")
    except StopIteration:
        pass
    return out
