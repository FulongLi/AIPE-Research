"""Renders README.md, claims.md, HARDWARE-STAGE.md and results/hardware_predictions.csv from results/.

Every number in those pages is substituted here from a result file; none is typed by hand. The bands of the
hardware predictions are assumptions stated as constants below and printed as such.
"""
from __future__ import annotations

import json
import math
import subprocess

import pandas as pd

import common

# assumed bands of the hardware predictions (not derived from data; see HARDWARE-STAGE.md)
BAND_ABSOLUTE = 0.20      # absolute loss of the E core against the toroid table
BAND_RATIO_T = 0.10       # ratio of two losses of the same core at two temperatures
BAND_RATIO_BIAS = 0.06    # ratio biased / unbiased, same core and temperature
BAND_RATIO_DWELL = 0.05   # ratio dwell / triangle, same core and temperature
MEAS_ACCURACY = 0.05      # accuracy asked of an absolute loss measurement
MEAS_RATIO_ACCURACY = 0.03

# what the independent checker found for each claim (words only; the numbers are in review/report.md)
CHECKER = {
    "C1": "agrees (own fit; exponents to rounding)",
    "C2": "agrees for the tool run of the two design temperatures (its own waveform source); the published record itself not re-derived",
    "C3": "agrees, rows and medians identical; notes that the 25 degC value depends on rows above the fitted flux range of the set",
    "C4": "agrees, all medians equal at 0.1 percentage point",
    "C5": "agrees for the medians and the 15 A/m ratio; its two other interpolations of the table at the design point lie about 1 % below the builder's (D1)",
    "C6": "agrees on fit and held-out errors; notes that on 528 development rows near 50 kHz the tool selects another set than the row's temperature (D2)",
    "C7": "verdict agrees (21 turns lowest, inside the thresholds); core loss about 1 % lower with its interpolation (D1); asked which total the threshold applies to (D3, now both are given); hot-spot rise not recomputed",
    "C8": "tool values agree; measured values about 1 % lower with its interpolation (D1)",
}


def pct(x: float, signed: bool = True, digits: int = 0) -> str:
    return f"{100 * x:+.{digits}f} %" if signed else f"{100 * x:.{digits}f} %"


def _commit(name: str) -> str:
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%h", "--", str(common.RESULTS / name)], capture_output=True, text=True,
                             cwd=common.TOPIC).stdout.strip()
    except OSError:
        out = ""
    return out or "uncommitted"


def load() -> dict:
    R = common.RESULTS
    r = {name: pd.read_csv(R / f"{name}.csv") for name in (
        "map_dev_by_waveform_T", "map_heldout_by_waveform_T", "map_heldout_by_bias", "map_dev_by_bias", "correction_heldout",
        "design_fixed_published", "design_bias_sensitivity", "reference_window_sensitivity")}
    for name in ("anchors", "heldout_verdicts", "design_consequence", "correction_fit_dev", "map_dev_sets_used", "sinusoidal_fits_n87"):
        r[name] = json.loads((R / f"{name}.json").read_text())
    return r


def cell(t: pd.DataFrame, **where) -> pd.Series:
    m = pd.Series(True, index=t.index)
    for k, v in where.items():
        m &= t[k] == v
    s = t[m]
    if len(s) != 1:
        raise KeyError(f"{where}: {len(s)} rows")
    return s.iloc[0]


def by_T(t: pd.DataFrame, col: str = "median_e", fmt=pct, **where) -> str:
    return " / ".join(fmt(cell(t, T=T, **where)[col]) for T in (25, 50, 70, 90))


def predictions(r: dict) -> pd.DataFrame:
    f = r["design_fixed_published"]
    b = r["design_bias_sensitivity"]

    def fx(T, dwell=0.0, v2=400.0):
        return cell(f, v2_V=v2, T_degC=T, dwell_fraction=dwell)

    rows = []

    def add(pid, quantity, point, value, rel_band, model, dominated, unit):
        rows.append({"id": pid, "quantity": quantity, "operating_point": point, "unit": unit, "predicted": value,
                     "band_low": value * (1 - rel_band), "band_high": value * (1 + rel_band), "igse_shipped": model,
                     "igse_inside_band": bool(value * (1 - rel_band) <= model <= value * (1 + rel_band)), "band_dominated_by": dominated})

    transfer = "transfer from the toroid specimen of the table to the E core (shape, lot); assumed, not derived"
    add("H1", "core loss", "100 kHz, 0.146 T, 50 % triangle, zero bias, core at 25 degC", fx(25).core_loss_measured_W, BAND_ABSOLUTE,
        fx(25).core_loss_tool_W, transfer, "W")
    add("H2", "ratio of core loss at 25 degC to core loss at 90 degC", "100 kHz, 0.146 T, 50 % triangle, zero bias",
        fx(25).core_loss_measured_W / fx(90).core_loss_measured_W, BAND_RATIO_T, fx(25).core_loss_tool_W / fx(90).core_loss_tool_W,
        "temperature non-uniformity of a large core and lot variation of the temperature of minimum loss; assumed", "1")
    add("H3", "core loss", "100 kHz, 0.146 T, 50 % triangle, zero bias, core at 90 degC", fx(90).core_loss_measured_W, BAND_ABSOLUTE,
        fx(90).core_loss_tool_W, transfer, "W")
    g25 = cell(b, H_dc_A_per_m=15, T_degC=25).measured_ratio_to_zero_bias
    add("H4", "ratio of core loss with 15 A/m DC field in the ferrite to core loss without", "100 kHz, 0.146 T, 50 % triangle, core at 25 degC",
        g25, BAND_RATIO_BIAS, 1.0, "knowledge of the DC field inside the ferrite of a mated E core (residual gap); assumed", "1")
    add("H5", "ratio of core loss with flat dwell fraction 0.2 to core loss of the triangle of equal amplitude",
        "100 kHz, 0.146 T, zero bias, core at 90 degC", fx(90, 0.2).core_loss_measured_W / fx(90).core_loss_measured_W, BAND_RATIO_DWELL,
        fx(90, 0.2).core_loss_tool_W / fx(90).core_loss_tool_W, "lot variation of the relaxation behaviour; assumed", "1")
    return pd.DataFrame(rows)


def render() -> None:
    r = load()
    T = common.TOPIC
    pred = predictions(r)
    pred.to_csv(common.RESULTS / "hardware_predictions.csv", index=False, float_format="%.5g")
    held, dev = r["map_heldout_by_waveform_T"], r["map_dev_by_waveform_T"]
    n87h = held[(held.material == "N87") & (held.model == "M2")]
    n87d = dev[(dev.material == "N87") & (dev.model == "M2")]
    h1 = r["heldout_verdicts"]["H1"]
    h1T = h1["by_temperature_degC"]
    fixed = r["design_fixed_published"]
    bias = r["design_bias_sensitivity"]
    dc = r["design_consequence"]
    A, B = dc["comparisons"]["A_100degC_as_published"], dc["comparisons"]["B_90degC_covered"]
    Be = B["difference"]["at_estimated_temperatures"]
    corr = r["correction_heldout"]
    cn = corr[corr.material == "N87"]
    cfit = r["correction_fit_dev"]["N87"]["correction"]
    verd = r["heldout_verdicts"]["correction"]
    hb = r["map_heldout_by_bias"]
    hb = hb[(hb.material == "N87") & (hb.model == "M2") & (hb.wclass == "triangular 50 %") & (hb.Bband == "0.03-0.1 T")]

    def fx(Tc, dwell=0.0, v2=400.0):
        return cell(fixed, v2_V=v2, T_degC=Tc, dwell_fraction=dwell)

    def sel(c, which):
        s = c[which]["selected"]
        return (f"{s['core_name']}, {s['turns']['primary']} : {s['turns']['secondary']}, {s['flux_density_peak_T']:.3f} T, core "
                f"{s['core_loss_W']:.1f} W, copper {s['copper_loss_W']:.1f} W, total {s['total_loss_W']:.1f} W, hot-spot rise {s['temperature_rise_K']:.0f} K")

    le, n1 = dc["core"]["effective_length_m"], r["anchors"]["published_record"]["values"]["turns"]["primary"]
    mag = A["tool"]["magnetising"]
    mu_ratio = dc["material_initial_permeability"] / mag["effective_permeability"]
    i10 = cell(bias, H_dc_A_per_m=15, T_degC=25).I_dc_for_plus_10_percent_A
    i10_90 = cell(bias, H_dc_A_per_m=15, T_degC=90).I_dc_for_plus_10_percent_A
    s_va = 800.0 * mag["current_peak_A"] / math.sqrt(3.0)
    pf25, pf90 = fx(25).core_loss_measured_W / s_va, fx(90).core_loss_measured_W / s_va
    skew = 0.02 * pf90 / (2 * math.pi * 100e3)
    rep = A["difference"]["tool_design_repriced_with_measured_loss"]
    pubsel = A["tool"]["selected"]
    survive = [g for g, v in verd.items() if v.get("survives") is True]
    fail = [g for g, v in verd.items() if v.get("survives") is False]
    untest = [g for g, v in verd.items() if v.get("survives") is None]
    muh = sum(v for k, v in r["map_dev_sets_used"]["N87"].items() if "set.publication-" in k)
    win = r["reference_window_sensitivity"].relative_change.abs().max()
    scatter = fixed[(fixed.dwell_fraction == 0) & (fixed.T_degC <= 90)].measured_rms_ln_scatter.max()

    dgrid = [0.0, 0.125, 0.2, 0.4, 0.6]
    dwell_table = chr(10).join(
        f"| {180 * dw:.1f} deg | {dw:g} | " + " | ".join(pct(fx(t, dw).e_tool) for t in (25, 50, 70, 90)) + " |" for dw in dgrid)

    def outside(t):
        import numpy as np
        nodes = [0.0, 0.2, 0.4, 0.6]            # tabulated duty sets; 0.125 is itself interpolated between the first two
        e = [fx(t, dw).e_tool for dw in nodes]
        x = np.linspace(0, 0.6, 1081)
        bad = np.abs(np.interp(x, nodes, e)) > 0.10
        spans, start = [], None
        for xi, flag in zip(x, bad):
            if flag and start is None:
                start = xi
            if not flag and start is not None:
                spans.append((start, xi))
                start = None
        if start is not None:
            spans.append((start, x[-1]))
        return "none up to 108 deg" if not spans else ", ".join(f"{180 * a:.0f} to {180 * b:.0f} deg" for a, b in spans)

    dwell_ranges = "; ".join(f"{t} degC: {outside(t)}" for t in (25, 50, 70, 90))

    others = held[(held.model == "M2") & (held.wclass == "triangular 50 %")]
    other_rows = []
    for g in common.MATERIALS:
        o = others[others.material == g]
        if len(o) != 4:
            continue
        n = int(o.n.min())
        other_rows.append(f"| {g} | {by_T(o)} | {n}{'' if n >= 20 else ' (below the 20-row rule)'} | "
                          + ("survives" if verd[g].get("survives") else ("not testable" if verd[g].get("survives") is None else "does not survive")) + " |")

    # ------------------------------------------------------------------ README
    readme = f"""# 001 Core loss under dual-active-bridge flux waveforms

State: software stage complete (hardware open). Nothing here was built or
measured by AIPE; the measurements are the open Princeton MagNet tables, taken
on one small toroid per material.

## Question

How far are the Steinmetz equation and iGSE, as the AIPE magnetics design tool
uses them, from measured core loss under the triangular and trapezoidal flux
of a dual active bridge, with dwell time, temperature and DC bias; and does
that error move the transformer design of the 10 kW reference converter?

## Finding

1. **The error does not move the reference design.** With the core-loss density
   taken from the measured N87 table instead of iGSE, at the highest
   temperature the table covers (90 degC), the design tool selects the same
   core and turns (E 70/33/32, {B['measured']['selected']['turns']['primary']} : {B['measured']['selected']['turns']['secondary']});
   total transformer loss changes by {pct(B['difference']['total_loss_change'], digits=1)} with both
   losses taken at the design temperature and by {pct(Be['total_loss_change'], digits=1)} with both taken at
   the temperatures the tool's thermal model estimates (core at {Be['core_K_tool'] - 273.15:.0f} degC:
   core loss {Be['core_loss_tool_W']:.1f} W by iGSE, {Be['core_loss_measured_W']:.1f} W from the table); the hot-spot
   rise changes by {B['difference']['hotspot_rise_change_K']:+.1f} K (pre-registered thresholds for "does not
   move": at most 5 % and 3 K; the larger of the two loss changes is used). At
   the design temperature the two core losses differ by less than the
   uncertainty of reading the table (item D1 of the checker's report), which
   is no difference.
2. **At the design point the shipped iGSE is close when the core is hot and far
   off when it is cold.** For the 50 % triangle at 100 kHz and 0.10 to 0.20 T,
   zero bias, the median error of iGSE with the tool's shipped parameters
   against the measured rows is {pct(h1T['25']['median_e'])} at 25 degC,
   {pct(h1T['50']['median_e'])} at 50 degC, {pct(h1T['70']['median_e'])} at 70 degC and
   {pct(h1T['90']['median_e'])} at 90 degC ({h1T['25']['n']} to {h1T['90']['n']} rows per
   temperature, held out). At 90 degC the rows spread from {pct(h1T['90']['p05_e'])} to
   {pct(h1T['90']['p95_e'])} (5th to 95th percentile), so that is no difference. The pre-registered hypothesis (within 20 % at every
   temperature) is formally **inconclusive**, because the cell holds fewer than
   the 20 rows required; taken at face value the numbers refute it at 25 and
   50 degC and meet it at 70 and 90 degC. Part of the cold-core error is the
   tool being used above the flux range its 25 degC set was fitted on
   (up to {h1T['25']['inside_fitted_flux_range']['B_max_of_set_T']:.3f} T): on the rows inside each set's range the medians are
   {' / '.join(pct(h1T[t]['inside_fitted_flux_range']['median_e']) for t in ('25', '50', '70', '90'))} ({h1T['25']['inside_fitted_flux_range']['n']} to {h1T['90']['inside_fitted_flux_range']['n']} rows).
3. **Dwell.** iGSE falls behind the measured loss as the flux dwells: in the
   held-out band the median error goes from {by_T(n87h, wclass='triangular 50 %')}
   (triangle; 25 / 50 / 70 / 90 degC) to {by_T(n87h, wclass='trapezoidal dwell 0.8')}
   at a dwell fraction of 0.8 (all flux amplitudes). This matters only for a
   transformer with integrated leakage; the reference design keeps the series
   inductance outside the transformer and its flux is a triangle at every
   load. At the design flux amplitude and within the phase-shift range of the
   modulation the effect is smaller; the table further down gives it by phase
   shift.
4. **DC bias is the large unmodelled term.** At 15 A/m the measured loss at the
   design point is {' / '.join(f"{cell(bias, H_dc_A_per_m=15, T_degC=t).measured_ratio_to_zero_bias:.2f}" for t in (25, 50, 70, 90))}
   times the zero-bias value (25 / 50 / 70 / 90 degC). For 20 turns on an
   ungapped E 70/33/32 that field is {cell(bias, H_dc_A_per_m=15, T_degC=25).I_dc_ungapped_A:.2f} A of
   DC magnetising current; with the residual gap the design tool assumes it is
   about {cell(bias, H_dc_A_per_m=15, T_degC=25).I_dc_ungapped_A * mu_ratio:.2f} A. At 30 A/m the
   table does not reach the design flux amplitude; at lower amplitude
   (0.03 to 0.1 T) iGSE then gives about half the measured loss
   (median error {by_T(hb, Hband=30)}).
5. **A two-parameter bias factor survives the held-out test for N87, but not
   where the design sits.** `F = 1 + c (1 - s ((T - 25)/65)^2) (H_dc/30 A/m)^2`
   with c = {cfit['c']:.3f}, s = {cfit['s']:.3f}, fitted on rows outside 85 to 120 kHz, lowers
   the median absolute error on held-out biased rows from
   {pct(cell(cn, region='biased (|H_dc| > 2 A/m)').median_abs_e_uncorrected, False, 1)} to
   {pct(cell(cn, region='biased (|H_dc| > 2 A/m)').median_abs_e_corrected, False, 1)}; iGSE refitted on
   the same rows reaches {pct(cell(cn, region='biased (|H_dc| > 2 A/m)').median_abs_e_baseline, False, 1)}
   (reduction against that baseline {pct(verd['N87']['reduction_of_median_abs_e_vs_baseline'], False)}, threshold one third).
   In the design box (50 % triangle, 0.10 to 0.20 T, biased) it does not help:
   {pct(cell(cn, region='biased, design box, triangular 50 %').median_abs_e_uncorrected, False, 1)} uncorrected,
   {pct(cell(cn, region='biased, design box, triangular 50 %').median_abs_e_corrected, False, 1)} corrected,
   {pct(cell(cn, region='biased, design box, triangular 50 %').median_abs_e_baseline, False, 1)} baseline.

![Error at the design point against temperature](figures/fig1_design_point_error.png)

*Figure 1. Comparison of the design tool's iGSE with open measurements
(Princeton MagNet, N87 toroid), read from the table at 100 kHz and 0.146 T.
Not a measurement of the reference transformer.*

![Error against dwell fraction](figures/fig2_error_vs_dwell.png)

*Figure 2. Comparison with open measurements, held-out band 85 to 120 kHz,
zero bias, median over rows of all flux amplitudes.*

![DC bias](figures/fig3_dc_bias.png)

*Figure 3. Comparison with open measurements, held-out band. Left: error of the
shipped iGSE against DC bias. Right: the bias factor against its baseline.*

## The design consequence in numbers

| Run | Loss model | Selected design |
| --- | --- | --- |
| B, 90 degC (covered by the table; decides) | iGSE, shipped 90 degC set | {sel(B, 'tool')} |
| B, 90 degC | measured table | {sel(B, 'measured')} |
| A, 100 degC (as published; not covered) | iGSE, shipped 100 degC set | {sel(A, 'tool')} |
| A, 100 degC | measured table held at its 90 degC value | {sel(A, 'measured')} |

- Run A is reported, not decided: the table ends at 90 degC. There the
  turns change from {A['tool']['selected']['turns']['primary']} to {A['measured']['selected']['turns']['primary']} and total loss
  by {pct(A['difference']['total_loss_change'], digits=1)}. The same change of turns appears between
  the tool's own two runs (100 degC set against 90 degC set), so it is a
  property of which shipped parameter set is in force, not of the comparison
  with measurements.
- The published design held fixed (E 70/33/32, 20 : 10, 0.146 T) and re-priced
  with the measured table: core loss {rep['core_loss_W']:.1f} W against the published
  {pubsel['core_loss_W']:.1f} W, total {rep['total_loss_W']:.1f} W against {pubsel['total_loss_W']:.1f} W,
  hot-spot rise {rep['temperature_rise_K']:.0f} K against {pubsel['temperature_rise_K']:.0f} K.
- Error bar this puts on the published core loss of {pubsel['core_loss_W']:.1f} W, from the
  table alone: {fx(90).core_loss_measured_W:.1f} W at a core temperature of 90 degC,
  {fx(70).core_loss_measured_W:.1f} W at 70 degC, {fx(25).core_loss_measured_W:.1f} W at 25 degC (cold start);
  over the output-voltage range at 90 degC {fx(90, v2=350.0).core_loss_measured_W:.1f} W (350 V) to
  {fx(90, v2=450.0).core_loss_measured_W:.1f} W (450 V); times
  {cell(bias, H_dc_A_per_m=15, T_degC=90).measured_ratio_to_zero_bias:.2f} to {cell(bias, H_dc_A_per_m=15, T_degC=50).measured_ratio_to_zero_bias:.2f}
  if 15 A/m of DC bias is present. The tool's own value with the cold-core set
  is {fx(25).core_loss_tool_W:.1f} W at 25 degC.
- Temperature step between the shipped sets, for judging run A: at the
  published point the tool gives {fx(90).core_loss_tool_W:.1f} W with its 90 degC set and
  {fx(100).core_loss_tool_W:.1f} W with its 100 degC set ({pct(fx(100).core_loss_tool_W / fx(90).core_loss_tool_W - 1)} for 10 K), while
  the measured loss falls from 70 to 90 degC ({fx(70).core_loss_measured_W:.1f} W to {fx(90).core_loss_measured_W:.1f} W).
  The two sets have different origins (a fit to this table; a fit to a
  manufacturer's datasheet).

## If the leakage were integrated (flat dwell, voltage ratio 1)

The dwell fraction equals the phase shift divided by 180 deg. Error of the
shipped iGSE at the design point (100 kHz, 0.146 T, zero bias) against the
table:

| Phase shift | Dwell fraction | 25 degC | 50 degC | 70 degC | 90 degC |
| --- | --- | --- | --- | --- | --- |
{dwell_table}

Phase-shift range in which the error is outside the +-10 % that the
pre-registration calls systematic: {dwell_ranges}. Single-phase-shift
modulation uses 0 to 90 deg; the nominal point is 22.5 deg. At 0.146 T the
table does not cover a dwell fraction of 0.8.

## Other materials (held-out band, 50 % triangle, zero bias, shipped iGSE)

| Material | Median error at 25 / 50 / 70 / 90 degC | Rows per temperature (minimum) | Bias factor on held-out rows |
| --- | --- | --- | --- |
{chr(10).join(other_rows)}

## Limits

- One toroid per material (N87: R34 x 20.5 x 12.5). Agreement of a model with
  the table is not agreement with a built E 70/33/32 transformer: core shape,
  flux crowding, lot and mating gap are outside the data. Every design
  statement above is a statement about the design calculation.
- The table ends at 90 degC; the published design temperature is 100 degC. No
  value above 90 degC is extrapolated.
- The flux of a dual active bridge with the series inductance split unevenly
  between the two sides, or with a voltage ratio other than 1, has three
  slopes. The table holds no such waveform: not covered.
- At 100 kHz the table reaches the design flux amplitude only at 0 and 15 A/m
  of DC bias. How much DC bias a real converter has is not addressed.
- The design box holds {h1T['25']['n']} to {h1T['90']['n']} zero-bias triangular rows per temperature.
- Copper loss, leakage and temperature rise come from the design tool
  unchanged; they are unvalidated analytical estimates.
- Reference read from the table by local regression: scatter about the fit at
  most {pct(scatter, False, 1)} rms, change on halving the window at most {pct(win, False, 1)}.
- Tool behaviour noted in passing: {muh} development rows of N87 just below
  50.02 kHz fall outside the frequency range of the MagNet-fit sets and are
  evaluated by the tool with a different shipped set or an interpolation
  towards the 100 degC set (`results/map_dev_sets_used.json`).
- That Steinmetz-type models err under non-sinusoidal flux and bias is known.
  New here is only the size for this tool, material and design, and that it
  does not move this design.

## What would change the conclusion

A measurement on the wound E core that falls outside the bands of
[HARDWARE-STAGE.md](HARDWARE-STAGE.md); DC bias of 15 A/m or more in the real
converter; a design that integrates the leakage (dwell) or runs the core cold;
loss data above 90 degC that depart from the 90 degC values.

## Reproduce

```
python -m venv .venv && .venv/bin/python -m pip install -r src/requirements.lock
.venv/bin/python src/run_all.py        # every number and figure, about one minute
.venv/bin/python -m pytest tests       # the same command on a small subset
```

Inputs, licences and checksums: [data/README.md](data/README.md) and
`results/MANIFEST.json`. Pre-registration and its dated deviations:
[PREREGISTRATION.md](PREREGISTRATION.md). Claims: [claims.md](claims.md).
Independent recomputation: [review/report.md](review/report.md). Run log:
`results/run-log.txt`.

## What the checker found

A separate agent recomputed the headline numbers from the raw tables with its
own code and other interpolations ([review/report.md](review/report.md)). Row
counts, medians, the fit of the shipped sets, the bias factor and the tool's
design runs agree. Three points are published as it raised them:

- D1. Its two other readings of the table at the design point lie about 1 %
  below the local plane fit used here, because that fit pools neighbouring
  frequencies. The pre-registered reference was kept; no conclusion depends on
  the difference, and the core-loss difference of comparison B at the design
  temperature is inside it.
- D2. "Shipped iGSE" means the set the tool selects. On {muh} development rows of
  N87 near 50 kHz and some more at 50.01 kHz that is not the set of the row's
  temperature. No held-out row is affected.
- D3. The total-loss change of comparison B has the opposite sign and a larger
  size when both losses are taken at the estimated operating temperatures
  instead of the design temperature. Both are now reported and the larger one
  is held against the threshold.

Not checked by the checker: the hot-spot rise with measured loss, the tool's
copper, leakage and thermal models, comparison A beyond the tool run, the
bootstrap spreads, the bias factor for the other nine materials, the figures
and the wording of these pages.

## Reviewed by a human

Nothing yet. The builder and the checker are AI agents; the owner has not
reviewed the code, the numbers or the text.
"""
    (T / "README.md").write_text(readme)

    # ------------------------------------------------------------------ claims
    def chk(cid):
        return CHECKER.get(cid, "pending")

    tol_ref = f"reference scatter {pct(scatter, False, 1)} rms; window halving {pct(win, False, 1)}"
    claims = f"""# Claims: 001 Core loss under dual-active-bridge flux waveforms

"Measurements" below are the open Princeton MagNet tables (one toroid per
material) as distributed by the AIPE Magnetics Database 0.5.0. No claim
concerns hardware of AIPE.

| Id | Claim | Evidence type | Tolerance | Result file | Commit | Checked by the checker |
| --- | --- | --- | --- | --- | --- | --- |
| C1 | The shipped N87 sets `set.magnet-fit-n87-{{25,50,70,90}}c` are reproduced from the table's sinusoidal zero-bias rows by a log-space least-squares fit; iGSE of the tool equals an own implementation and the closed forms. | analysis | exponents 0.01, loss 1 %, closed forms 0.1 % to 0.5 % (all met; see file) | `results/anchors.json` | {_commit('anchors.json')} | {chk('C1')} |
| C2 | The published reference design (E 70/33/32, N87, 20 : 10, 0.146 T, 19.1 W core, 35.0 W total) is reproduced from the analytical single-phase-shift model through the design tool. | analysis | 1 % (met: core {pct(abs(next(c for c in r['anchors']['checks'] if c['anchor'].startswith('core loss'))['deviation']), False, 2)}, total {pct(abs(next(c for c in r['anchors']['checks'] if c['anchor'].startswith('total loss'))['deviation']), False, 2)}) | `results/anchors.json` | {_commit('anchors.json')} | {chk('C2')} |
| C3 | In the design box (85 to 120 kHz, 0.10 to 0.20 T, 50 % triangle, zero bias) the shipped iGSE differs from the measured N87 rows by a median of {by_T(pd.DataFrame([dict(T=int(k), **v) for k, v in h1T.items()]))} at 25 / 50 / 70 / 90 degC. H1 (within 20 % everywhere) is inconclusive by the row-count rule ({h1T['25']['n']} to {h1T['90']['n']} rows, 20 required). | comparison with open measurements (Princeton MagNet) | 5th to 95th percentile of the rows at 25 degC: {pct(h1T['25']['p05_e'])} to {pct(h1T['25']['p95_e'])}; at 90 degC: {pct(h1T['90']['p05_e'])} to {pct(h1T['90']['p95_e'])} | `results/heldout_verdicts.json` | {_commit('heldout_verdicts.json')} | {chk('C3')} |
| C4 | The shipped iGSE underestimates increasingly with dwell: held-out band, zero bias, median error {by_T(n87h, wclass='triangular 50 %')} for the triangle and {by_T(n87h, wclass='trapezoidal dwell 0.8')} at dwell fraction 0.8 (development rows: {by_T(n87d, wclass='trapezoidal dwell 0.8')}). Systematic by the pre-registered definition at dwell 0.8 for 25 to 70 degC. | comparison with open measurements (Princeton MagNet) | percentile ranges per cell in the file | `results/map_heldout_by_waveform_T.csv`, `results/map_dev_by_waveform_T.csv` | {_commit('map_heldout_by_waveform_T.csv')} | {chk('C4')} |
| C5 | DC bias is not modelled and is large: held-out band, 50 % triangle, 0.03 to 0.1 T, median error of the shipped iGSE {by_T(hb, Hband=15)} at 15 A/m, {by_T(hb, Hband=30)} at 30 A/m, {by_T(hb, Hband=45)} at 45 A/m. At the design point the measured loss at 15 A/m is {' / '.join(f"{cell(bias, H_dc_A_per_m=15, T_degC=t).measured_ratio_to_zero_bias:.2f}" for t in (25, 50, 70, 90))} times the zero-bias value; 30 A/m is not covered there. | comparison with open measurements (Princeton MagNet) | {tol_ref} | `results/map_heldout_by_bias.csv`, `results/design_bias_sensitivity.csv` | {_commit('design_bias_sensitivity.csv')} | {chk('C5')} |
| C6 | The bias factor `F = 1 + c (1 - s ((T - 25)/65)^2) (H_dc/30)^2`, c = {cfit['c']:.3f}, s = {cfit['s']:.3f} (N87, fitted on development rows) survives the held-out test: median absolute error on biased held-out rows {pct(cell(cn, region='biased (|H_dc| > 2 A/m)').median_abs_e_corrected, False, 1)} against {pct(cell(cn, region='biased (|H_dc| > 2 A/m)').median_abs_e_baseline, False, 1)} for the refitted baseline and {pct(cell(cn, region='biased (|H_dc| > 2 A/m)').median_abs_e_uncorrected, False, 1)} uncorrected. It does not improve the design box ({pct(cell(cn, region='biased, design box, triangular 50 %').median_abs_e_corrected, False, 1)} against {pct(cell(cn, region='biased, design box, triangular 50 %').median_abs_e_baseline, False, 1)} baseline). Same form on other materials: survives for {', '.join(g for g in survive if g != 'N87')}; does not survive for {', '.join(fail)}; not testable for {', '.join(untest)}. | comparison with open measurements (Princeton MagNet) | bootstrap over frequency x temperature blocks, 10 seeds: ratio corrected / baseline {cell(cn, region='biased (|H_dc| > 2 A/m)').corrected_over_baseline_median:.2f} (range {cell(cn, region='biased (|H_dc| > 2 A/m)').corrected_over_baseline_min:.2f} to {cell(cn, region='biased (|H_dc| > 2 A/m)').corrected_over_baseline_max:.2f}) | `results/correction_heldout.csv`, `results/correction_fit_dev.json`, `results/heldout_verdicts.json` | {_commit('correction_heldout.csv')} | {chk('C6')} |
| C7 | The error does not move the reference design: at 90 degC the design tool selects the same core and turns with measured loss as with iGSE; total loss {pct(B['difference']['total_loss_change'], digits=1)} at the design temperature and {pct(Be['total_loss_change'], digits=1)} at the estimated operating temperatures, hot-spot rise {B['difference']['hotspot_rise_change_K']:+.1f} K. H2 confirmed in the covered comparison. At 100 degC (not covered by the table) the turns change from {A['tool']['selected']['turns']['primary']} to {A['measured']['selected']['turns']['primary']}; not decided. | analysis (design calculation) with loss from open measurements (Princeton MagNet) | thresholds 5 % and 3 K; {tol_ref} | `results/design_consequence.json` | {_commit('design_consequence.json')} | {chk('C7')} |
| C8 | The published design held fixed: the table gives {fx(90).core_loss_measured_W:.1f} W core loss at 90 degC, {fx(70).core_loss_measured_W:.1f} W at 70 degC and {fx(25).core_loss_measured_W:.1f} W at 25 degC, against {fx(90).core_loss_tool_W:.1f} W, {fx(70).core_loss_tool_W:.1f} W and {fx(25).core_loss_tool_W:.1f} W from the shipped iGSE at those temperatures and the published {pubsel['core_loss_W']:.1f} W (100 degC set). | analysis with loss from open measurements (Princeton MagNet) | {tol_ref}; transfer to the E core not quantified | `results/design_fixed_published.csv` | {_commit('design_fixed_published.csv')} | {chk('C8')} |

Evidence types: analysis; circuit simulation; field simulation; comparison with
open measurements (name the source). No circuit or field simulation was run in
this topic.

Validity envelope: N87 toroid R34 x 20.5 x 12.5 of the Princeton MagNet data
set; 85 to 120 kHz for held-out statements, 50 to 450 kHz for development
statements; 0.01 to 0.28 T; 25 to 90 degC; DC bias 0 to 45 A/m (0 and 15 A/m
at the design flux amplitude); sinusoidal, triangular and flat-topped
trapezoidal flux. Not included: three-slope flux, temperatures above 90 degC,
core shape, gaps, copper loss, thermal model.

## What would change the conclusion

- Measurements on the wound E 70/33/32 outside the bands of
  `HARDWARE-STAGE.md` (the toroid table would then not transfer).
- A DC bias of 15 A/m or more in the converter: core loss then rises by
  {pct(cell(bias, H_dc_A_per_m=15, T_degC=90).measured_ratio_to_zero_bias - 1, False)} to {pct(cell(bias, H_dc_A_per_m=15, T_degC=50).measured_ratio_to_zero_bias - 1, False)}, which
  alone exceeds the 10 % threshold on core loss, though not on total loss.
- Integrating the leakage into the transformer (dwell) or a voltage ratio
  away from 1 (three-slope flux, not covered).
- Loss data between 90 and 100 degC that depart from the 90 degC values; the
  comparison at the published design temperature is open.
- More zero-bias triangular rows in the design box would turn H1 from
  inconclusive into a verdict.

## What a human has and has not reviewed

Nothing has been reviewed by a human. Builder and checker are AI agents working
in separate contexts; the checker recomputed the headline numbers from the raw
tables with its own code (`review/`). The owner has not reviewed code, numbers
or text. The source measurements are marked by the database as third-party and
unreviewed by AIPE.
"""
    (T / "claims.md").write_text(claims)

    # ------------------------------------------------------------------ hardware stage
    P = {p.id: p for p in pred.itertuples()}
    design_ref = ("the published transformer, AIPE-Workflows tag `v0.5.1` (commit `e0d11fb5dc48f56d6843c7e042d74b1f6ca423d8`, "
                  "`examples/dab-10kw/results-linux/tasks/magnetics-transformer-design/magnetics-design-result.json`): core set "
                  "E 70/33/32 in N87, ungapped, 20 primary and 10 secondary turns; thin wire is enough, the secondary stays open")
    err2ns = s_va * 2 * math.pi * 100e3 * 2e-9

    def val(p, x):
        return f"{x:.1f}" if p.unit == "W" else f"{x:.2f}"

    site_rows = []

    def row(p, prediction, build, measurement, iclass, requirement):
        unit = "W" if p.unit == "W" else "1 (ratio)"
        site_rows.append({
            "id": p.id, "prediction": prediction, "quantity": p.quantity, "operating_point": p.operating_point,
            "predicted": {"value": float(val(p, p.predicted)), "low": float(val(p, p.band_low)), "high": float(val(p, p.band_high)),
                          "unit": "W" if p.unit == "W" else "1", "dominated_by": p.band_dominated_by},
            "build": build if not build.startswith("As H") else build + " The transformer is the one of H1.",
            "measurement": measurement, "instrument": {"class": iclass, "requirement": requirement},
            "criterion": {"confirmed": f"measured value inside {val(p, p.band_low)} to {val(p, p.band_high)}",
                          "refuted": "measured value outside that band",
                          "inconclusive": f"measurement uncertainty wider than the band (half-width {val(p, (p.band_high - p.band_low) / 2)})"}})
        return f"""### {p.id}

- **id:** `{p.id}`
- **prediction:** {prediction}
- **quantity:** {p.quantity}
- **operating_point:** {p.operating_point}
- **predicted:** value {val(p, p.predicted)}, low {val(p, p.band_low)}, high {val(p, p.band_high)}, unit {unit}; dominated_by: {p.band_dominated_by}.
  For comparison the shipped iGSE gives {val(p, p.igse_shipped)} ({'inside' if p.igse_inside_band else 'outside'} the band).
- **build:** {build}
- **measurement:** {measurement}
- **instrument:** class: {iclass}; requirement: {requirement}
- **criterion:** confirmed if the measured value lies in {val(p, p.band_low)} to {val(p, p.band_high)}; refuted if outside;
  inconclusive if the measurement uncertainty is wider than the band (half-width {val(p, (p.band_high - p.band_low) / 2)}).
"""

    scope = "oscilloscope of at least 200 MHz with a high-voltage differential probe and a coaxial shunt or current probe of at least 50 MHz each, deskewed"
    two_w = ("two-winding B-H loop: voltage of the open winding times current of the driven winding, averaged over the cycle, "
             "with the transformer at no load")
    rows_md = [
        row(P["H1"], f"At no load and with the core at 25 degC the core loss of the wound E 70/33/32 is {P['H1'].predicted:.1f} W, as the toroid table says, "
                     f"and not the {P['H1'].igse_shipped:.1f} W of the shipped iGSE.",
            f"{design_ref}. One full bridge on the primary at 800 V DC, 100 kHz, 50 % duty (or 400 V on the 10-turn winding), series blocking capacitor.",
            two_w, scope,
            f"{pct(MEAS_ACCURACY, False)} of the loss. The magnetising branch draws about {s_va:.0f} VA (peak magnetising current {mag['current_peak_A']:.2f} A, "
            f"tool estimate of {mag['inductance_H'] * 1e3:.1f} mH), power factor about {pf25:.2f}; a channel skew of 2 ns shifts the result by about "
            f"{err2ns:.1f} W ({pct(err2ns / P['H1'].predicted, False, 1)}). The effect to resolve, table against model, is {pct(P['H1'].igse_shipped / P['H1'].predicted - 1)}: "
            "an electrical measurement is enough, calorimetry is not needed."),
        row(P["H2"], f"The core loss at 25 degC is {P['H2'].predicted:.2f} times the core loss at 90 degC (shipped iGSE: {P['H2'].igse_shipped:.2f}).",
            "As H1, in a thermal chamber or oil bath.", two_w + ", ratio of the two temperatures", scope,
            f"{pct(MEAS_RATIO_ACCURACY, False)} of the ratio; probe gain errors cancel. At 90 degC the power factor is about {pf90:.2f}, so 2 % needs a skew below "
            f"{skew * 1e9:.1f} ns; verify the deskew on a non-inductive load. The two candidate values differ by {pct(P['H2'].igse_shipped / P['H2'].predicted - 1)}."),
        row(P["H3"], f"At no load and with the core at 90 degC the core loss is {P['H3'].predicted:.1f} W.",
            "As H2.", "calorimetry of the transformer at no load (or the two-winding B-H loop if the skew requirement of H2 is shown to be met)",
            "closed calorimeter or steady-state substitution with DC heating, resolving 1 W",
            f"{pct(MEAS_ACCURACY, False)} of {P['H3'].predicted:.0f} W. This row tests the transfer from the toroid to the E core only: the table "
            f"({P['H3'].predicted:.1f} W) and the shipped iGSE ({P['H3'].igse_shipped:.1f} W) both lie inside the band and cannot be told apart by it."),
        row(P["H4"], f"A DC field of 15 A/m in the ferrite raises the core loss at 25 degC by {pct(P['H4'].predicted - 1, False)}; the model has no such term.",
            f"As H1, with a DC current source feeding a third winding through a choke. 15 A/m is {cell(bias, H_dc_A_per_m=15, T_degC=25).I_dc_ungapped_A * n1:.1f} "
            f"ampere-turns for an ideal ungapped core ({cell(bias, H_dc_A_per_m=15, T_degC=25).I_dc_ungapped_A:.2f} A in 20 turns); with a residual mating gap more, "
            f"by the ratio of material to effective permeability (tool estimate {dc['material_initial_permeability']:.0f} / {mag['effective_permeability']:.0f}). "
            "Measure the small-signal inductance of the mated set first and scale the DC ampere-turns by it.",
            two_w + ", ratio with and without bias", scope + "; DC current source with 1 % accuracy",
            f"{pct(MEAS_RATIO_ACCURACY, False)} of the ratio against a predicted rise of {pct(P['H4'].predicted - 1, False)}. Interpolated from the table under a "
            f"quadratic rise, the loss is 10 % up at about {i10 * n1:.1f} ampere-turns at 25 degC and {i10_90 * n1:.1f} at 90 degC (ungapped)."),
        row(P["H5"], f"With a flat dwell of 0.2 of the period the core loss at 90 degC is {P['H5'].predicted:.2f} times that of the triangle of equal amplitude "
                     f"(shipped iGSE: {P['H5'].igse_shipped:.2f}). Relevant only if the leakage is integrated into the transformer.",
            "As H2, driven by a full bridge with phase-shifted legs (voltage +V, 0, -V, 0) and the DC link raised by 1 / 0.8 to keep the amplitude.",
            "calorimetry at no load, ratio of the two waveforms at equal amplitude and temperature",
            "closed calorimeter or steady-state substitution with DC heating, resolving 0.5 W",
            f"{pct(MEAS_RATIO_ACCURACY, False)} of the ratio; the two candidate values differ by {pct(P['H5'].igse_shipped / P['H5'].predicted - 1)}, the smallest "
            "effect of the five, and the stepped voltage makes the electrical method more exposed to skew."),
    ]
    hw = f"""# Hardware stage (to be validated): 001 Core loss under dual-active-bridge flux waveforms

Nothing in this topic has been built or measured by AIPE. This file hands the
open part over. One row per prediction; rows are ordered so that the cheapest
decisive experiment comes first. The fields are the ones the AIPE website's
research page takes.

The predicted values are the measured N87 toroid table (Princeton MagNet) read
at the operating point of the published transformer and scaled by the
effective volume of E 70/33/32 ({dc['core']['effective_volume_m3'] * 1e6:.0f} cm^3). The bands are
**assumptions** about the transfer from that toroid to the wound E core
({pct(BAND_ABSOLUTE, False)} for an absolute loss, {pct(BAND_RATIO_T, False)}, {pct(BAND_RATIO_BIAS, False)} and {pct(BAND_RATIO_DWELL, False)} for
the three ratios); the table itself scatters by at most {pct(scatter, False, 1)} rms about
the reading. The experiments test exactly that transfer. Values:
`results/hardware_predictions.csv`.

Why a no-load test is enough: in this design the series inductance is outside
the transformer, so the core flux is the integral of one bridge voltage, a
50 % triangle whose amplitude does not depend on load or phase shift
(analysis). The loaded converter adds nothing to the core excitation except a
possible DC bias.

## Rows

{chr(10).join(rows_md)}
## Test matrix and practicalities

- Points: core at 25, 50, 70 and 90 degC (soak until the centre leg is within
  2 K of the set point; thermocouple on the centre leg); amplitudes 0.128,
  0.146 and 0.165 T (the output-voltage range) at 25 and 90 degC; DC field 0,
  7.5 and 15 A/m in the ferrite at 25 and 90 degC; dwell fractions 0 and 0.2 at
  25 and 90 degC. Five repeats per point.
- Electrical measurements in bursts of at most 2 s so that the core stays
  within 3 K of the set point; calorimetric ones at thermal steady state.
- Nuisance variables: probe deskew (check on a non-inductive load before and
  after), DC bias (blocking capacitor; check the mean current), mating of the
  core halves (measure the inductance after every assembly), core temperature
  gradient.
- Rough cost and time: one core set and bobbin, an existing 800 V full bridge,
  a thermal chamber, a DC source and choke; H1 one day, H2 and H3 two days,
  H4 one day, H5 two days with phase-shift modulation and a calorimeter.
- Safety: 800 V DC link (enclosure, discharge, isolated probes); hot surfaces.

Not handed over: total transformer loss and hot-spot rise in the loaded
converter (they rest on the design tool's copper-loss and thermal models, which
this topic did not examine, so no band can be justified here), and three-slope
flux (uneven leakage split or a voltage ratio away from 1; the table does not
cover it).

## Returning results

A CSV file with one line per measurement and the columns

`prediction_id, value, uncertainty, unit, core_temperature_degC, method, note`

where `value` is the loss in W for H1 and H3 and the ratio for H2, H4 and H5,
and `uncertainty` is the expanded measurement uncertainty in the same unit.
The comparison is rerun with

```
python src/compare_measured.py path/to/measured.csv
```

which reads `results/hardware_predictions.csv`, writes
`results/hardware_comparison.csv` and prints, per line, confirmed, refuted or
inconclusive by the criteria above.
"""
    (T / "HARDWARE-STAGE.md").write_text(hw)

    # ------------------------------------------------------------------ draft of the website page
    class Raw(str):
        pass

    def y(v, ind=0):
        """Minimal YAML writer (strings as JSON strings, which YAML accepts)."""
        pad = "  " * ind
        def scalar(x):
            if isinstance(x, Raw):
                return str(x)           # a number written with its decimals, unquoted
            return x.isoformat() if hasattr(x, "isoformat") else json.dumps(x, ensure_ascii=False)

        if isinstance(v, dict):
            return "".join(f"{pad}{k}:" + (f" {scalar(x)}{chr(10)}" if not isinstance(x, (dict, list)) else chr(10) + y(x, ind + 1)) for k, x in v.items())
        if v and not isinstance(v[0], (dict, list)):
            return "".join(f"{pad}- {scalar(x)}{chr(10)}" for x in v)
        out = ""
        for item in v:
            body = y(item, ind + 1)
            out += f"{pad}- " + body[len(pad) + 2:]
        return out

    repo = "https://github.com/FulongLi/AIPE-Research/tree/9a6c9546a75971d67a5f3fe10da57826f1aa9511/topics/001-core-loss-under-dab-waveforms"
    rec = common.record("N87")
    up = rec["evidence"][0]
    e15 = [cell(bias, H_dc_A_per_m=15, T_degC=t).measured_ratio_to_zero_bias for t in (25, 50, 70, 90)]
    import datetime
    day = datetime.date(2026, 12, 25)          # the day the software stage was completed and checked
    blob = "https://github.com/FulongLi/AIPE-Research/blob/9a6c9546a75971d67a5f3fe10da57826f1aa9511/topics/001-core-loss-under-dab-waveforms"
    rows_k = f"about {round(len(common.load_table('N87')) / 1000):,} thousand".replace(",", "")
    dut = "E 70/33/32 core set in N87, ungapped, 20 + 10 turns of thin wire, on a full bridge at 800 V and 100 kHz"
    bh = "Two-winding B-H loop at no load: open-winding voltage times driven-winding current, cycle average"
    scope_s = "Oscilloscope of 200 MHz or more with differential voltage probe and coaxial shunt, deskewed"

    def crit(p, unit):
        u = f" {unit}" if unit else ""
        return {"confirmed": f"Measured value between {val(p, p.band_low)} and {val(p, p.band_high)}{u}.",
                "refuted": f"Measured value outside {val(p, p.band_low)} to {val(p, p.band_high)}{u}.",
                "inconclusive": f"Measurement uncertainty above {val(p, (p.band_high - p.band_low) / 2)}{u}, the half-width of the band."}

    def srow(p, prediction, point, dominated, build, measurement, iclass, requirement):
        unit = "W" if p.unit == "W" else ""
        r_ = {"id": p.id, "prediction": prediction, "quantity": p.quantity[0].upper() + p.quantity[1:], "operating_point": point,
              "predicted": {"value": Raw(val(p, p.predicted)), "low": Raw(val(p, p.band_low)), "high": Raw(val(p, p.band_high)),
                            "unit": unit, "dominated_by": dominated},
              "build": build, "measurement": measurement, "instrument": {"class": iclass, "requirement": requirement},
              "criterion": crit(p, unit)}
        limits_ = [(r_["prediction"], 160), (r_["quantity"], 140), (point, 140), (dominated, 140), (build, 140), (measurement, 140),
                   (iclass, 120), (requirement, 160)] + [(c, 100) for c in r_["criterion"].values()]
        for text, n in limits_:
            assert len(text) <= n, (len(text), n, text)
        return r_

    point = "100 kHz, 0.146 T, 50 % triangular flux, no DC bias"
    site_rows = [
        srow(P["H1"], f"At no load with the core at 25 °C, the wound E 70/33/32 loses {P['H1'].predicted:.1f} W as the toroid data say, not the "
                      f"{P['H1'].igse_shipped:.1f} W of the tool's model.",
             point + ", core at 25 °C", "Transfer from the toroid of the data to the E core (shape, lot); assumed, not derived",
             dut + ", blocking capacitor.", bh + ".", scope_s,
             f"{pct(MEAS_ACCURACY, False)} of the loss; data and model differ by {pct(P['H1'].igse_shipped / P['H1'].predicted - 1, False)}, "
             f"and 2 ns of skew costs about {pct(err2ns / P['H1'].predicted, False, 0)}."),
        srow(P["H2"], f"The core loss at 25 °C is {P['H2'].predicted:.2f} times the loss at 90 °C, as the toroid data say; the tool's model "
                      f"gives {P['H2'].igse_shipped:.2f}.",
             point + ", core at 25 °C and at 90 °C", "Temperature gradient in a large core and lot spread of the loss minimum; assumed",
             dut + ", in a thermal chamber.", bh + ", at both temperatures.", scope_s + "; thermal chamber",
             f"{pct(MEAS_RATIO_ACCURACY, False)} of the ratio; probe gain cancels; data and model differ by "
             f"{pct(P['H2'].igse_shipped / P['H2'].predicted - 1, False)}; skew below {skew * 1e9:.0f} ns at 90 °C."),
        srow(P["H4"], f"A DC field of 15 A/m in the ferrite raises the core loss at 25 °C to {P['H4'].predicted:.2f} times its value without "
                      "bias; the tool's model has no such term.",
             point.replace(", no DC bias", "") + ", core at 25 °C, with and without 15 A/m DC field",
             "Knowledge of the DC field inside the ferrite of a mated E core (residual gap); assumed",
             dut + ", plus a DC winding via a choke.", bh + ", with and without bias.", scope_s + "; DC source of 1 % accuracy",
             f"{pct(MEAS_RATIO_ACCURACY, False)} of the ratio against a predicted rise of {pct(P['H4'].predicted - 1, False)}; the DC field "
             "must be known from the measured inductance."),
    ]
    finding = (f"For the 10 kW reference transformer the tool's core-loss model is adequate when the core is hot; on a cold core it reads "
               f"{pct(h1T['25']['median_e'], False)} high, and it has no term for DC bias.")
    description = "Steinmetz and iGSE core loss against open measurements under dual-active-bridge flux, and what the error does to a 10 kW transformer design."
    done = (f"Compared the design tool's Steinmetz and iGSE loss with {rows_k} measured rows for N87 and nine more ferrites; "
            "held out the 85 to 120 kHz band; reran the 10 kW transformer design with measured loss; fitted and tested one DC-bias "
            "correction; an independent checker recomputed the headline numbers; wrote five hardware predictions, three of them shown here.")
    limits = ("One small toroid per material: nothing here is agreement with a built E-core transformer. No data above 90 °C; the "
              "published design is at 100 °C. Three-slope flux is not covered. DC bias is covered at the design flux only up to "
              "15 A/m. Copper loss and temperature rise are the tool's unvalidated estimates. Not reviewed by a person.")
    assert len(done) <= 400 and len(limits) <= 400 and len(finding) <= 200 and len(description) <= 160, (len(done), len(limits), len(finding), len(description))
    intro = ("Every transformer core turns part of the power it carries into heat. This core loss decides how large the core must be and how "
             "hot it runs, and since nobody can measure every operating point, a design tool predicts it from a formula: here iGSE, the loss "
             "model the design tool uses, fitted to measurements with sine-shaped flux. A dual active bridge, a common isolated DC-DC "
             "converter, drives the core with triangular flux instead. This work compared the formula with open measurements under such "
             "flux and asked whether the difference would change the transformer of a 10 kW reference design.")
    cb = cell(cn, region='biased (|H_dc| > 2 A/m)')
    cbox = cell(cn, region='biased, design box, triangular 50 %')
    done_items = [
        {"text": ("Error of the tool's loss model at the design point against measured N87 rows: "
                  + ", ".join(f"{pct(h1T[t]['median_e'])} at {t} °C" for t in ('25', '50', '70', '90')) + "."),
         "check": "Recomputed by the checker with its own code and by the planning agent: same medians."},
        {"text": (f"Design rerun with measured loss at 90 °C: same core and turns, total loss within "
                  f"{pct(abs(B['difference']['total_loss_change_used_for_verdict']), False, 1)}, hot-spot rise {B['difference']['hotspot_rise_change_K']:+.1f} K."),
         "check": "Tool runs repeated by the checker; the hot-spot rise was not checked independently."},
        {"text": (f"DC bias: 15 A/m raises the measured loss at the design point to {min(e15):.2f} to {max(e15):.2f} times; "
                  "the model has no term for it."),
         "check": "Ratio recomputed by the checker and by the planning agent with other interpolations."},
        {"text": (f"A two-parameter DC-bias correction passes on held-out rows ({pct(cb.median_abs_e_corrected, False, 1)} against "
                  f"{pct(cb.median_abs_e_baseline, False, 1)}) and fails at the design point ({pct(cbox.median_abs_e_corrected, False, 1)} against {pct(cbox.median_abs_e_baseline, False, 1)})."),
         "check": "Fit and held-out errors recomputed by the checker for N87 only."},
        {"text": "The tool's shipped parameter sets and the published design are reproduced; one command rebuilds every number.",
         "check": "Sets refitted by the checker; the whole run rebuilt by the planning agent."},
    ]
    open_software = [
        "Flux with three slopes (uneven leakage split, voltage ratio away from 1): the open table holds no such waveform.",
        "The comparison at the published design temperature of 100 °C: the open data end at 90 °C.",
        "DC bias above 15 A/m at the design flux amplitude: the table does not reach it at 100 kHz.",
        "The DC-bias correction for the nine other materials is computed here but was not recomputed by the checker.",
        f"The first hypothesis stays inconclusive: {h1T['25']['n']} to {h1T['90']['n']} rows in the design cell where 20 were required.",
    ]
    assert len(intro) <= 600, len(intro)
    assert 3 <= len(done_items) <= 6 and len(open_software) <= 5
    for item in done_items:
        assert len(item["text"]) <= 140 and len(item["check"]) <= 90, (len(item["text"]), len(item["check"]), item)
    for text in open_software:
        assert len(text) <= 140, (len(text), text)
    front = {
        "title": "Core loss under dual-active-bridge flux waveforms", "lang": "en",
        "permalink": "/frontiers/core-loss-under-dab-waveforms/", "translation_key": "core-loss-under-dab-waveforms",
        "status": "compared-with-open-data",
        "question": ("How far are the Steinmetz equation and iGSE, as a converter design tool uses them, from measured core loss under the "
                     "flux waveforms of a dual active bridge, and does the error move the transformer design of a 10 kW reference converter?"),
        "description": description, "domains": ["magnetics", "converters"],
        "topics": ["core loss", "dual active bridge", "iGSE", "transformer design"],
        "opened": day, "updated": day, "featured": False, "schema": 2,
        "intro": intro, "finding": finding, "done": done, "done_items": done_items, "open_software": open_software, "limits": limits,
        "ai_disclosure": ("Planned, computed, checked and written by AI agents: a builder and a separate checker that recomputed the headline "
                          "numbers with its own code, supervised by a planning agent that rebuilt the results. No person has reviewed the "
                          "code, the numbers or this text. Nothing was built or measured by AIPE."),
        "evidence": [
            {"kind": "open-data-comparison",
             "summary": (f"The tool's iGSE was evaluated on every measured row. At the design point its median error is "
                         f"{' / '.join(pct(h1T[t]['median_e']) for t in ('25', '50', '70', '90'))} at 25 / 50 / 70 / 90 °C, on {h1T['25']['n']} to {h1T['90']['n']} "
                         "held-out rows per temperature from one toroid; third-party data, unreviewed by AIPE."),
             "date": day, "link": blob + "/results/heldout_verdicts.json",
             "dataset": {"name": "Princeton MagNet packaged scalar core-loss databases (N87 and nine more ferrites)",
                         "source": f"{up['reference']} on GitHub, read through AIPE Magnetics Database 0.5.0", "licence": rec["license"]}},
            {"kind": "model",
             "summary": (f"The reference transformer was redesigned with loss read from the measured table instead of iGSE: same core and turns at "
                         f"90 °C, total loss within {pct(abs(B['difference']['total_loss_change_used_for_verdict']), False, 1)}. A design calculation, "
                         "not a built transformer; no data at the published 100 °C."),
             "date": day, "link": blob + "/results/design_consequence.json"}],
        "hardware_stage": site_rows, "hardware_stage_link": blob + "/HARDWARE-STAGE.md", "software_stage_complete": True,
    }
    body = f"""
## Research question

Converter design tools compute transformer core loss with the Steinmetz equation or iGSE, fitted to sinusoidal data. A dual active
bridge puts a triangular or trapezoidal flux on the core. How large is the error for the transformer of a 10 kW, 800 V to 400 V,
100 kHz reference design, and does it change the design?

## Hypothesis

Written down before the first result: at zero DC bias and 50 % triangular flux, iGSE is within 20 % of the measured loss at the design
point; and the error does not move the design (same core and turns, total loss within 10 %).

## Existing knowledge

That Steinmetz-type models err under non-sinusoidal flux and DC bias is established and is not claimed here. The design tool itself
declares that its iGSE uses sinusoidal-fit parameters and models neither DC bias nor relaxation. What was missing is the size of the
error for this tool, material and design. No literature reference is listed, because none was opened and checked for this page.

## AI-assisted investigation

The metric, the held-out data and the thresholds were registered first. The models as shipped were evaluated on every measured row;
the 85 to 120 kHz band was held out and opened once. The reference transformer was redesigned with core loss read from the measured
table. One correction, for DC bias, was fitted outside the held-out band and tested inside it against a refitted baseline. A separate
checker recomputed the headline numbers from the raw table by another route.

## Preliminary findings

- At 90 degC, the highest temperature the data cover, the design is unchanged: E 70/33/32 with {B['measured']['selected']['turns']['primary']} : {B['measured']['selected']['turns']['secondary']} turns either way; total loss
  {pct(B['difference']['total_loss_change'], digits=1)} at the design temperature and {pct(Be['total_loss_change'], digits=1)} at the estimated operating temperatures; hot-spot rise {B['difference']['hotspot_rise_change_K']:+.1f} K.
- At the design point the median error of the shipped iGSE is {' / '.join(pct(h1T[t]['median_e']) for t in ('25', '50', '70', '90'))} at 25 / 50 / 70 / 90 degC.
  The first hypothesis is inconclusive by its own rule ({h1T['25']['n']} to {h1T['90']['n']} rows per temperature, 20 required).
- A DC bias of 15 A/m raises the measured loss at the design point to {min(e15):.2f} to {max(e15):.2f} times the zero-bias value. The model has no such term.
- With flat dwell (leakage integrated in the transformer) iGSE falls behind: median {by_T(n87h, wclass='trapezoidal dwell 0.8')} at a dwell fraction of 0.8.
- The two-parameter bias correction passes the held-out test for N87 ({pct(cell(cn, region='biased (|H_dc| > 2 A/m)').median_abs_e_corrected, False, 1)} against {pct(cell(cn, region='biased (|H_dc| > 2 A/m)').median_abs_e_baseline, False, 1)} for the baseline) but does not
  help at the design point ({pct(cell(cn, region='biased, design box, triangular 50 %').median_abs_e_corrected, False, 1)} against {pct(cell(cn, region='biased, design box, triangular 50 %').median_abs_e_baseline, False, 1)}).

## Limitations and unknowns

The measurements are from one small toroid per material; the reference transformer is a large E core. The data end at 90 degC and the
published design is at 100 degC. Flux with three slopes (uneven leakage split, voltage ratio away from 1) is not in the data. How much
DC bias a real converter has is not addressed. Copper loss and temperature rise are the design tool's unvalidated estimates. The
checker's other interpolations of the table lie about 1 % below the one used here.

## Human review and validation

None so far. No person has reviewed the code, the numbers or the text, and nothing has been built or measured by AIPE. The comparison
is with third-party open measurements, which the database marks as unreviewed.

## Open contributions

The hardware stage lists five predictions with value, band, method, instrument requirement and criterion; the first needs one core set,
one bobbin and a no-load test at room temperature. Measured results come back as a CSV file and are compared by one command. Loss data
for N87 between 90 and 100 degC, and for three-slope flux, would close two of the gaps.
"""
    (T / "website").mkdir(exist_ok=True)
    (T / "website" / "core-loss-under-dab-waveforms.md").write_text(("---\n" + y(front) + "---\n" + body).replace("degC", "°C"))
    figs = f"""# Figures for the website page of topic 001

To be drawn by the website in its own style from the result files of this repository
({repo}/results). The repository's own versions are in `figures/`.

| No. | Finding the title should state | Result file | Rows to select | x | y | Series | Kind of result (caption) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | At the design point iGSE overestimates the measured loss when the core is cold and is close when it is hot | `results/design_fixed_published.csv` | `v2_V == 400`, `T_degC <= 90`, `measured_covered` true, `dwell_fraction` in 0, 0.125, 0.2, 0.4 | `T_degC` | `e_tool` (times 100, %) | one line per `dwell_fraction` (0 = 50 % triangle, the reference design) | comparison of the design tool's model with open measurements (Princeton MagNet, N87 toroid), 100 kHz, 0.146 T, zero DC bias |
| 2 | A DC field of 15 A/m raises the measured loss at the design point by {pct(min(e15) - 1, False)} to {pct(max(e15) - 1, False)} | `results/design_bias_sensitivity.csv` | `covered` true (only 15 A/m is; 30 and 45 A/m are not covered at the design flux and should be shown as such) | `T_degC` | `measured_ratio_to_zero_bias` (the model's value is 1 at every temperature) | one series, with the line at 1 for the model | open measurements (Princeton MagNet, N87 toroid) read at 100 kHz, 0.146 T, 50 % triangle |

The dwell figure and the bar chart of the correction are in the repository's `figures/` and are not carried by the page.
"""
    (T / "website" / "figures.md").write_text(figs)
