"""The stages of the analysis. Each writes files under results/ and reads nothing typed by hand."""
from __future__ import annotations

import json
import math
import platform
import subprocess
import sys
from importlib import metadata

import numpy as np
import pandas as pd

import analysis
import common
import design as design_mod
import models
from common import MATERIALS, load_table, write_json


def _table(grade: str, subset: bool) -> pd.DataFrame:
    d = load_table(grade)
    if not subset:
        return d
    keep = d.held.values.copy()          # subset: the held-out band in full, every 25th row elsewhere
    keep[::25] = True
    return d[keep].reset_index(drop=True)


def _grades(subset: bool) -> list[str]:
    return ["N87"] if subset else list(MATERIALS)


def _check(name, value, expected, tol, kind="rel") -> dict:
    dev = abs(value / expected - 1.0) if kind == "rel" else abs(value - expected)
    return {"anchor": name, "value": value, "expected": expected, "deviation": dev, "tolerance": tol, "kind": kind, "pass": bool(dev <= tol)}


def anchors(subset: bool = False) -> None:
    out = {"checks": []}
    ev = models.tool_evaluator("N87")
    sets = {s.id: s for s in ev.sets}
    # 1. closed forms, own implementation against the tool
    from aipe_magnetics_design.data_access import FluxShape
    s = sets["set.magnet-fit-n87-90c"]
    k, a, b = s.k.magnitude("W/m^3"), s.alpha, s.beta
    f, B, T = 100e3, 0.1, 363.15
    tool_sin = ev.loss_density(f, B, T, FluxShape.sinusoid()).loss_density
    tool_tri = ev.loss_density(f, B, T, FluxShape.triangular(0.5)).loss_density
    own_sin = float(models.igse(k, a, b, [f], [B], ["sinusoidal"], [np.nan], [np.nan])[0])
    own_tri = float(models.igse(k, a, b, [f], [B], ["triangular"], [0.5], [0.5])[0])
    # iGSE evaluated on a finely sampled sinusoid must return the Steinmetz value
    n = 20000
    th = np.linspace(0, 1, n + 1)
    bs = np.sin(2 * np.pi * th)
    sampled = models.igse_ki(k, a, b) * (2 * B) ** b * f ** a * float(np.sum(np.abs(np.diff(bs) / 2.0) ** a * np.diff(th) ** (1 - a)))
    closed_ratio = models.igse_ki(k, a, b) / k * 2 ** b * 2 * 0.5 ** (1 - a)      # triangle / sinusoid, closed form
    out["checks"] += [
        _check("iGSE on a sampled sinusoid equals Steinmetz (own)", sampled, k * f ** a * B ** b, 1e-3),
        _check("Steinmetz, own against tool, 100 kHz 0.1 T 90 degC", own_sin, tool_sin, 1e-3),
        _check("iGSE 50 % triangle, own against tool", own_tri, tool_tri, 1e-3),
        _check("iGSE triangle / sinusoid ratio against closed form (tool)", tool_tri / tool_sin, closed_ratio, 5e-3),
    ]
    # 2. the shipped MagNet-fit sets reproduced from the sinusoidal zero-bias rows of the table
    d = _table("N87", subset)
    fits = analysis.sinusoidal_fits(d, analysis.FIT_WINDOWS["M3"])
    for T_C, p in fits.items():
        s = sets[f"set.magnet-fit-n87-{T_C}c"]
        ks, as_, bs_ = s.k.magnitude("W/m^3"), s.alpha, s.beta
        out["checks"] += [
            _check(f"alpha of set.magnet-fit-n87-{T_C}c refitted from the table", p["alpha"], as_, 0.01, "abs"),
            _check(f"beta of set.magnet-fit-n87-{T_C}c refitted from the table", p["beta"], bs_, 0.01, "abs"),
            _check(f"loss at 100 kHz, 0.1 T, {T_C} degC: refit against shipped set", p["k"] * 1e5 ** p["alpha"] * 0.1 ** p["beta"],
                   ks * 1e5 ** as_ * 0.1 ** bs_, 0.01),
        ]
    out["sinusoidal_fit_residual"] = {str(T): {"rms_ln_residual": p["rms_ln_residual"], "n": p["n"]} for T, p in fits.items()}
    # 3. the published reference design
    r = design_mod.run_design(373.15)
    sel = r["selected"]
    rec, rec_sha = common.published_design()
    v = rec["values"]
    best = next(c for c in rec["data"]["candidates"] if c["id"] == rec["data"]["selected_candidate"])
    published = {"core_name": best["core_name"], "turns": {"primary": int(v["turns_primary"]["quantity"]["value"]),
                                                              "secondary": int(v["turns_secondary"]["quantity"]["value"])},
                 "flux_density_peak_T": v["flux_density_peak"]["quantity"]["value"], "core_loss_W": v["core_loss"]["quantity"]["value"],
                 "total_loss_W": v["total_loss"]["quantity"]["value"]}
    out["published_record"] = {"source": common.PUBLISHED_DESIGN_URL, "sha256": rec_sha, "values": published}
    out["checks"] += [
        {"anchor": "selected core and turns of the published design", "value": [sel["core_name"], sel["turns"]],
         "expected": [published["core_name"], published["turns"]], "pass": sel["core_name"] == published["core_name"] and sel["turns"] == published["turns"]},
        _check("peak flux density of the published design", sel["flux_density_peak_T"], published["flux_density_peak_T"], 0.01),
        _check("core loss of the published design", sel["core_loss_W"], published["core_loss_W"], 0.01),
        _check("total loss of the published design", sel["total_loss_W"], published["total_loss_W"], 0.01),
    ]
    out["all_pass"] = all(c["pass"] for c in out["checks"])
    write_json("anchors.json", out)
    for c in out["checks"]:
        print(("PASS " if c["pass"] else "FAIL ") + c["anchor"], c.get("deviation", ""))
    if not out["all_pass"] and not subset:
        raise SystemExit("a sanity anchor failed; see results/anchors.json")


def _fits_n87(d: pd.DataFrame) -> dict:
    return {name: analysis.sinusoidal_fits(d, w) for name, w in analysis.FIT_WINDOWS.items()}


def _map(stage: str, subset: bool, held: bool) -> None:
    tables: dict[str, list] = {}
    sets_used = {}
    for grade in _grades(subset):
        d = _table(grade, subset)
        fits = _fits_n87(d) if grade == "N87" else None          # sinusoidal rows of the whole table (as the tool's fit)
        if fits:
            write_json("sinusoidal_fits_n87.json", fits)
        part = d[d.held == held]
        e = analysis.errors(grade, part, fits)
        # a shipped set named after its publication's author is recorded by year only (no person's name in this repository)
        sets_used[grade] = e.set_M2.str.replace(r"set\.[a-z]+-(\d{4})-", r"set.publication-\1-", regex=True).value_counts().to_dict()
        for name, t in analysis.maps(e, stage, grade).items():
            tables.setdefault(name, []).append(t)
        print(grade, len(part), flush=True)
    common.RESULTS.mkdir(exist_ok=True)
    for name, parts in tables.items():
        pd.concat(parts).to_csv(common.RESULTS / f"map_{stage}_{name}.csv", index=False, float_format="%.5g")
    write_json(f"map_{stage}_sets_used.json", sets_used)


def map_dev(subset: bool = False) -> None:
    _map("dev", subset, held=False)


def correction(subset: bool = False) -> None:
    """DC-bias correction and its baseline, both fitted on development rows only."""
    out = {}
    for grade in _grades(subset):
        d = _table(grade, subset)
        dev = d[~d.held]
        p2, _ = models.tool_predict(grade, dev, "igse")
        out[grade] = {"correction": analysis.fit_bias(dev.P.values / p2, dev.H.values, dev["T"].values),
                      "baseline_refit_igse": analysis.refit_igse(dev), "rows": int(len(dev))}
        print(grade, out[grade]["correction"], flush=True)
    write_json("correction_fit_dev.json", out)


def _stats(e: np.ndarray) -> float:
    return float(np.median(np.abs(e)))


def heldout(subset: bool = False) -> None:
    """Opens the held-out band once: the error map of every model, H1, and the correction against its baseline."""
    _map("heldout", subset, held=True)
    fit = json.loads((common.RESULTS / "correction_fit_dev.json").read_text())
    rows, h1 = [], {}
    for grade in _grades(subset):
        d = _table(grade, subset)
        h = d[d.held].reset_index(drop=True)
        p2, _ = models.tool_predict(grade, h, "igse")
        c = fit[grade]["correction"]
        base = {int(k): v for k, v in fit[grade]["baseline_refit_igse"].items()}
        e = {"uncorrected": p2 / h.P.values - 1,
             "corrected": p2 * analysis.bias_factor(h.H.values, h["T"].values, c["c"], c["s"]) / h.P.values - 1,
             "baseline": analysis.own_predict(h, base) / h.P.values - 1}
        biased = (h.H.abs() > common.ZERO_BIAS).values
        blocks = (h.f.round(-3).astype(int).astype(str) + "/" + h["T"].astype(str)).values
        ids = {b: np.flatnonzero(blocks == b) for b in np.unique(blocks)}
        names = list(ids)
        for region, mask in (("biased (|H_dc| > 2 A/m)", biased), ("zero bias", ~biased), ("biased, DAB waveforms", biased & h.dab.values),
                             ("biased, design box, triangular 50 %", biased & h.B.between(*common.DESIGN_BOX_B).values & (h.wclass == "triangular 50 %").values)):
            if mask.sum() < 20:
                continue
            row = {"material": grade, "region": region, "n": int(mask.sum())}
            for m, v in e.items():
                row[f"median_abs_e_{m}"] = _stats(v[mask])
                row[f"median_e_{m}"] = float(np.median(v[mask]))
            # bootstrap over (frequency x temperature) blocks: 10 seeds of 200 resamples
            seeds = {m: [] for m in e}
            ratio = []
            for seed in range(10):
                rng = np.random.default_rng(seed)
                acc = {m: [] for m in e}
                for _ in range(200 if not subset else 20):
                    pick = np.concatenate([ids[names[i]] for i in rng.integers(0, len(names), len(names))])
                    pick = pick[mask[pick]]
                    if len(pick) == 0:
                        continue
                    for m, v in e.items():
                        acc[m].append(_stats(v[pick]))
                for m in e:
                    seeds[m].append(float(np.median(acc[m])))
                ratio.append(float(np.median(np.array(acc["corrected"]) / np.array(acc["baseline"]))))
            for m in e:
                row[f"boot_median_{m}"] = float(np.median(seeds[m]))
                row[f"boot_min_{m}"], row[f"boot_max_{m}"] = float(min(seeds[m])), float(max(seeds[m]))
            row["corrected_over_baseline_median"], row["corrected_over_baseline_min"], row["corrected_over_baseline_max"] = (
                float(np.median(ratio)), float(min(ratio)), float(max(ratio)))
            rows.append(row)
        if grade == "N87":
            # H1: design box, triangular 50 %, zero bias, per temperature
            box = h[(h.wclass == "triangular 50 %") & h.B.between(*common.DESIGN_BOX_B) & (h.H.abs() <= common.ZERO_BIAS)]
            eb = pd.Series(p2[box.index] / box.P.values - 1, index=box.index)
            bmax = {int(round(st.temperature.value - 273.15)): st.flux_density_range.max for st in models.tool_evaluator("N87").sets
                    if st.id.startswith("set.magnet-fit")}
            for T, g in box.groupby("T"):
                h1[str(T)] = common.summarise(eb[g.index])
                inside = g[g.B <= bmax[int(T)]]
                h1[str(T)]["inside_fitted_flux_range"] = {"B_max_of_set_T": bmax[int(T)], **common.summarise(eb[inside.index])}
    t = pd.DataFrame(rows)
    t.to_csv(common.RESULTS / "correction_heldout.csv", index=False, float_format="%.5g")
    verdicts = {}
    for grade, g in t.groupby("material"):
        if not g.region.str.startswith("biased (").any():
            verdicts[grade] = {"survives": None, "note": "no held-out rows with DC bias for this material: not testable"}
            continue
        b = g[g.region.str.startswith("biased (")].iloc[0]
        z = g[g.region == "zero bias"]
        gain = 1.0 - b.median_abs_e_corrected / b.median_abs_e_baseline
        harm = float(z.median_abs_e_corrected.iloc[0] - z.median_abs_e_uncorrected.iloc[0]) if len(z) else float("nan")
        verdicts[grade] = {"reduction_of_median_abs_e_vs_baseline": float(gain), "change_outside_region_points": harm * 100,
                           "survives": bool(gain >= 1 / 3 and (math.isnan(harm) or harm <= 0.02))}
    ok = all(v["n"] >= 20 for v in h1.values()) and len(h1) == 4
    write_json("heldout_verdicts.json", {
        "H1": {"cell": "N87, held-out band, design box 0.10-0.20 T, triangular 50 %, |H_dc| <= 2 A/m, model M2", "by_temperature_degC": h1,
               "threshold_median_abs_e": 0.20,
               "verdict": "inconclusive" if not ok else ("confirmed" if all(v["median_abs_e"] <= 0.20 for v in h1.values()) else "refuted")},
        "correction": verdicts})
    print(json.dumps(verdicts.get("N87"), indent=1), json.dumps(h1, indent=1))


def design(subset: bool = False) -> None:
    """Design consequence: the reference transformer with core loss from the measured table."""
    from aipe_magnetics_design.data_access import FluxShape, core_data
    from reference import Reference
    d = _table("N87", subset)
    R = Reference(d)
    ev = models.tool_evaluator("N87")
    core = core_data("core.tdk-e70-33-32")
    ve, le = core.effective_volume, core.effective_length
    pub = json.loads((common.RESULTS / "anchors.json").read_text())["published_record"]["values"]
    b_nom, n1 = pub["flux_density_peak_T"], pub["turns"]["primary"]

    # 1. the published design held fixed (E 70/33/32, 20 : 10): loss density by temperature, output voltage and dwell
    rows = []
    for v2 in (350.0, 400.0, 450.0):
        B = b_nom * v2 / 400.0
        for T in (25, 50, 70, 90, 100):
            for dwell in (0.0, 0.125, 0.2, 0.4, 0.6, 0.8):
                if dwell and v2 != 400.0:
                    continue        # flat dwell needs a voltage ratio of 1
                shape = FluxShape.triangular(0.5) if dwell == 0 else FluxShape.trapezoidal(0.5 - dwell / 2.0)
                tool = ev.loss_density(100e3, B, T + 273.15, shape, policy="warn")
                r = R.at(100e3, B, T, dwell)
                rows.append({"v2_V": v2, "B_T": B, "T_degC": T, "dwell_fraction": dwell, "Pv_tool_W_per_m3": tool.loss_density,
                             "tool_sets": "+".join(tool.sets), "Pv_measured_W_per_m3": r["Pv"], "measured_rms_ln_scatter": r["rms_ln"],
                             "measured_covered": r["covered"], "measured_temperature_clamped": r["clamped"],
                             "core_loss_tool_W": tool.loss_density * ve, "core_loss_measured_W": r["Pv"] * ve,
                             "e_tool": tool.loss_density / r["Pv"] - 1 if r["covered"] else float("nan")})
    fixed = pd.DataFrame(rows)
    fixed.to_csv(common.RESULTS / "design_fixed_published.csv", index=False, float_format="%.6g")

    # 1b. the reference at the design point with the regression window halved (in log space): numerical sensitivity
    import reference as refmod
    sens = []
    for T in (25, 50, 70, 90):
        full = R.at(100e3, b_nom, T)
        saved = (refmod.F_WINDOW, refmod.B_WINDOW, refmod.MIN_ROWS)
        refmod.F_WINDOW, refmod.B_WINDOW, refmod.MIN_ROWS = math.sqrt(saved[0]), math.sqrt(saved[1]), 4
        try:
            half = Reference(d).at(100e3, b_nom, T)
        finally:
            refmod.F_WINDOW, refmod.B_WINDOW, refmod.MIN_ROWS = saved
        sens.append({"T_degC": T, "Pv_window_full_W_per_m3": full["Pv"], "rows_full": full.get("n"), "Pv_window_halved_W_per_m3": half["Pv"],
                     "rows_halved": half.get("n"), "covered_halved": half["covered"], "relative_change": half["Pv"] / full["Pv"] - 1})
    pd.DataFrame(sens).to_csv(common.RESULTS / "reference_window_sensitivity.csv", index=False, float_format="%.6g")

    # 2. DC bias at the design point (triangular 50 %, 100 kHz, published flux amplitude)
    bias = []
    for level in (15, 30, 45):
        Rb = Reference(d, level - 2.0, level + 2.0)
        for T in (25, 50, 70, 90):
            a, b = R.at(100e3, b_nom, T), Rb.at(100e3, b_nom, T)
            g = b["Pv"] / a["Pv"] if (a["covered"] and b["covered"]) else float("nan")
            bias.append({"H_dc_A_per_m": level, "T_degC": T, "covered": bool(a["covered"] and b["covered"]), "reason": b["reason"],
                         "measured_ratio_to_zero_bias": g, "I_dc_ungapped_A": level * le / n1,
                         "H_dc_for_plus_10_percent_A_per_m": level * math.sqrt(0.10 / (g - 1.0)) if g == g and g > 1 else float("nan")})
    bias = pd.DataFrame(bias)
    bias["I_dc_for_plus_10_percent_A"] = bias.H_dc_for_plus_10_percent_A_per_m * le / n1
    bias.to_csv(common.RESULTS / "design_bias_sensitivity.csv", index=False, float_format="%.6g")

    # 3. the design rerun: A as published (100 degC, not covered by the table), B covered (90 degC)
    from aipe_magnetics_design.data_access import material_data
    mu_i = material_data("N87").initial_permeability
    out = {"core": {"id": core.id, "effective_volume_m3": ve, "effective_length_m": le, "effective_area_m2": core.effective_area},
           "material_initial_permeability": getattr(mu_i, "value", mu_i), "comparisons": {}}
    for name, T in (("A_100degC_as_published", 373.15), ("B_90degC_covered", 363.15)):
        tool, meas = design_mod.run_design(T), design_mod.run_design(T, reference=R)
        st, sm = tool["selected"], meas["selected"]
        # the tool's selected design, re-priced with measured loss (same core, turns, winding)
        same = next((c for c in meas["ranking"] if c["id"] == st["id"]), None)
        point = R.at(100e3, sm["flux_density_peak_T"], min(T - 273.15, 90.0))
        diff = {"core_changed": st["core_name"] != sm["core_name"], "turns_changed": st["turns"] != sm["turns"],
                "total_loss_change": sm["total_loss_W"] / st["total_loss_W"] - 1, "core_loss_change": sm["core_loss_W"] / st["core_loss_W"] - 1,
                "hotspot_rise_change_K": sm["temperature_rise_K"] - st["temperature_rise_K"], "selected_infeasible": not sm["feasible"],
                "reference_rms_ln_scatter_at_selected_point": point["rms_ln"], "reference_covered_at_selected_point": point["covered"],
                "tool_design_repriced_with_measured_loss": same}
        et, em = tool["at_estimated_temperatures"], meas["at_estimated_temperatures"]
        if et and em:
            diff["at_estimated_temperatures"] = {
                "core_K_tool": tool["core_K_selected"], "core_K_measured": meas["core_K_selected"],
                "core_loss_tool_W": et["core_W"], "core_loss_measured_W": em["core_W"], "total_loss_tool_W": et["total_W"],
                "total_loss_measured_W": em["total_W"], "core_loss_change": em["core_W"] / et["core_W"] - 1,
                "total_loss_change": em["total_W"] / et["total_W"] - 1}
        moves = (diff["core_changed"] or diff["turns_changed"] or abs(diff["total_loss_change"]) > 0.10
                 or abs(diff["hotspot_rise_change_K"]) > 5 or diff["selected_infeasible"])
        worst_total = max(abs(diff["total_loss_change"]), abs(diff.get("at_estimated_temperatures", {}).get("total_loss_change", 0.0)))
        moves = moves or worst_total > 0.10
        stays = (not diff["core_changed"] and not diff["turns_changed"] and worst_total <= 0.05
                 and abs(diff["hotspot_rise_change_K"]) <= 3)
        diff["total_loss_change_used_for_verdict"] = worst_total
        unresolved = (not point["covered"]) or point["rms_ln"] > abs(math.log(sm["core_loss_W"] / st["core_loss_W"]))
        if name.startswith("A"):
            verdict = "not decided here: the design temperature is outside the measured range"
        elif moves:
            verdict = "moves the design"
        elif stays:
            verdict = "does not move the design"
        else:
            verdict = "inconclusive"
        diff["difference_of_core_loss_resolved_by_reference"] = not unresolved
        out["comparisons"][name] = {"tool": tool, "measured": meas, "difference": diff, "verdict": verdict}
        print(name, verdict, {k: v for k, v in diff.items() if k != "tool_design_repriced_with_measured_loss"})
    write_json("design_consequence.json", out)


def figures(subset: bool = False) -> None:
    import figures as fig
    fig.make()


def report(subset: bool = False) -> None:
    if subset:
        return                      # the pages are rendered from the full results only
    import report as rep
    rep.render()


def manifest() -> None:
    """Checksums of inputs and results, tool versions, and the commit of this repository."""
    def version(name):
        try:
            return metadata.version(name)
        except metadata.PackageNotFoundError:
            return None
    data = {}
    for grade in MATERIALS:
        rec = common.record(grade)
        art = rec["artifacts"][0]
        csv = common.CACHE / f"{MATERIALS[grade]}.csv"
        data[grade] = {"record": rec["id"], "licence": rec["license"], "rows": len(load_table(grade)),
                       "database_table_sha256": art["sha256"], "exported_csv_sha256": common.sha256(csv),
                       "upstream": {k: rec["evidence"][0][k] for k in ("reference", "locator", "version", "sha256", "license")}}
    results = {p.name: common.sha256(p) for p in sorted(common.RESULTS.glob("*")) if p.is_file() and p.name != "MANIFEST.json"}
    figs = {p.name: common.sha256(p) for p in sorted(common.FIGURES.glob("*.png"))}
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=common.TOPIC).stdout.strip()
    except OSError:
        commit = None
    if common.RESULTS == common.TOPIC / "results":
        _data_readme(data)
    write_json("MANIFEST.json", {
        "command": "python src/run_all.py", "repository_commit_at_run": commit,
        "python": platform.python_version(), "platform": platform.platform(),
        "packages": {n: version(n) for n in ("aipe-magnetics-database", "aipe-magnetics-design", "aipe-electrical", "aipe-core", "numpy", "scipy", "pandas", "matplotlib")},
        "data": data, "results_sha256": results, "figures_sha256": figs})


def _data_readme(data: dict) -> None:
    """data/README.md: source, version, licence and checksums of every table, from the database records."""
    rows = [f"| {g} | `{d['record']}` | {d['rows']} | {d['licence']} | `{d['upstream']['locator']}` | `{d['upstream']['sha256']}` | "
            f"`{d['database_table_sha256']}` | `{d['exported_csv_sha256']}` |" for g, d in data.items()]
    up = data["N87"]["upstream"]
    text = f"""# Data of topic 001

No measured data are stored in this repository. `src/run_all.py` fetches every
table at run time from the pinned package `aipe-magnetics-database==0.5.0`
(CLI `aipe-magnetics-db measurements table <record> --csv <file>`) into
`data/cache/` (ignored by git). This file and `results/MANIFEST.json` are
written by that command from the database records and the files it read.

Source of all ten tables: Princeton MagNet, packaged scalar core-loss
databases, repository `{up['reference']}`, commit `{up['version']}`, licence
{up['license']} as recorded by the AIPE Magnetics Database (record field `license`,
evidence `evidence.princeton-magnet-source`). The database marks the records
as third-party and unreviewed by AIPE and flags small negative DC-bias values.
One toroid specimen per material; the specimen, method and instruments of each
table are in its record (`aipe-magnetics-db record <record>`, fields
`properties.specimen`, `properties.method`, `properties.instrument`).

| Material | Record | Rows | Licence | Upstream file | Upstream SHA-256 | Database table SHA-256 | Exported CSV SHA-256 |
| --- | --- | --- | --- | --- | --- | --- | --- |
{chr(10).join(rows)}

Other inputs, read at run time and not copied:

| Input | Source | Version |
| --- | --- | --- |
| Steinmetz parameter sets (`set.magnet-fit-*`, `set.tdk-datasheet-fit-n87-100c` and one publication-based N87 set for 25 degC) and the core catalogue | AIPE Magnetics Database 0.5.0 through AIPE Magnetics Design 0.8.0 | tags `v0.5.0`, `v0.8.0` (commit `ee9d704fedd62c19c558dadad657d865688e4b20`) |
| DAB operating point and Component Stress document | AIPE Electrical Design 0.6.0, `aipe-electrical dab-sps stress` | tag `v0.6.0` (commit `31d76ee037376651ac481f7f40103d3864a9b8f2`) |
| Published reference design (values compared in `results/anchors.json`) | AIPE-Workflows `examples/dab-10kw/results-linux/tasks/magnetics-transformer-design/magnetics-design-result.json` | tag `v0.5.1` (commit `e0d11fb5dc48f56d6843c7e042d74b1f6ca423d8`) |

The N87 100 degC parameter set is a fit to a manufacturer datasheet made by the
AIPE Magnetics Database. Its parameters are not stored here; only loss values
computed with it appear in `results/`.

Tool commands were taken from the AIPE Registry (tag `v0.4.1`, commit
`6117678404e4c46db910cd413f0ba8e4c803175b`).
"""
    (common.TOPIC / "data" / "README.md").write_text(text)
