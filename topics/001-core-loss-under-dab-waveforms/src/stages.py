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
import design
import models
from common import MATERIALS, load_table, write_json


def _table(grade: str, subset: bool) -> pd.DataFrame:
    d = load_table(grade)
    return d.iloc[::25].reset_index(drop=True) if subset else d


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
    r = design.run_design(373.15)
    sel = r["selected"]
    published = {"core_name": "E 70/33/32", "turns": {"primary": 20, "secondary": 10}, "flux_density_peak_T": 0.14642751016888786,
                 "core_loss_W": 19.137732467396347, "total_loss_W": 35.04564941449877}
    out["published_record"] = {"source": "AIPE-Workflows v0.5.1 examples/dab-10kw/results-linux/tasks/magnetics-transformer-design/"
                                         "magnetics-design-result.json", "values": published}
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
        sets_used[grade] = e.set_M2.value_counts().to_dict()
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
            for T, g in box.groupby("T"):
                h1[str(T)] = common.summarise(eb[g.index])
    t = pd.DataFrame(rows)
    t.to_csv(common.RESULTS / "correction_heldout.csv", index=False, float_format="%.5g")
    verdicts = {}
    for grade, g in t.groupby("material"):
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
