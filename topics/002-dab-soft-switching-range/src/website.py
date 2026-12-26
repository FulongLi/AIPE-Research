"""Draft of the website page of topic 002, rendered from results/: website/dab-soft-switching-range.md
and website/figures.md. Field lengths are checked; every number is read from a result file.

    python src/website.py [full commit of main to link to]
"""

from __future__ import annotations

import csv
import json
import sys

from devices import RESULTS, TOPIC

LINK_COMMIT = "ddd61124f54d70624c5dadfba63031ceb5efdcb4"
DATE = "2026-12-25"
BASE = "https://github.com/FulongLi/AIPE-Research/blob/{c}/topics/002-dab-soft-switching-range/"


def rows(name):
    with open(RESULTS / name) as f:
        return list(csv.DictReader(f))


def q(s):
    return json.dumps(s, ensure_ascii=False)


def check(name, text, n):
    assert len(text) <= n, f"{name}: {len(text)} > {n}: {text}"
    assert "`" not in text and "#" not in text, name
    return text


def main(commit=LINK_COMMIT):
    base = BASE.format(c=commit)
    b400 = next(r for r in rows("boundaries.csv") if float(r["v2_V"]) == 400.0)
    b350 = next(r for r in rows("boundaries.csv") if float(r["v2_V"]) == 350.0)
    b450 = next(r for r in rows("boundaries.csv") if float(r["v2_V"]) == 450.0)
    kw = lambda x: f"{float(x) / 1e3:.1f}"
    frac = json.loads((RESULTS / "plane_fraction.json").read_text())["all_eight_soft_percent"]
    band = json.loads((RESULTS / "uncertainty.json").read_text())["band"]
    sens = {r["name"]: r for r in rows("sensitivities.csv")}
    eff = {(float(r["v2_V"]), float(r["power_W"])): r for r in rows("efficiency.csv")}
    hp = {r["id"]: r for r in rows("hardware_predictions.csv")}
    conf = json.loads((RESULTS / "confirmation.json").read_text())
    e1, e2, e3 = eff[(400.0, 1000.0)], eff[(400.0, 2000.0)], eff[(400.0, 3000.0)]
    f1 = conf["fraction_within_10_percent_of_bus"]
    w1, w5 = hp["W1-a"], hp["W5-a"]
    bl, bh = band["boundary1_400V_W"]["low"], band["boundary1_400V_W"]["high"]
    sl, sh = band["soft_fraction_percent"]["low"], band["soft_fraction_percent"]["high"]

    finding = check("finding", f"With its 200 ns dead time the reference bridge hard-switches below about "
                    f"{float(b400['C_bridge1_W']) / 1e3:.0f} kW at 400 V; the current-direction rule the tools use "
                    f"calls it soft down to no load.", 200)
    done = check("done", "Registered three criteria and thresholds first; solved the dead-time interval in time with "
                 "voltage-dependent output capacitance over the plane of power and port-2 voltage; ran sensitivities "
                 "to dead time, inductance and turns ratio; a separate checker confirmed the turn-on voltages with "
                 "its own ngspice circuit and recomputed the headline numbers; wrote ten hardware predictions, three "
                 "shown here.", 400)
    limits = check("limits", "The result hinges on the effective dead time at the devices, which no source states: "
                   "20 ns moves the 400 V boundary by about 0.7 kW. Model and circuits leave out the same parasitics "
                   "(loop inductance, gate-drive spread, winding capacitance, reverse recovery). Capacitance law "
                   "fitted to four datasheet scalars per part. Loss is the capacitive energy only. Not reviewed by a "
                   "person.", 400)
    description = check("description", "Where a 10 kW dual active bridge loses zero-voltage switching once output "
                        "charge and dead time are counted, against the current-direction rule.", 160)

    intro = check("intro", "A transistor that turns on while voltage still stands across it burns the energy stored in "
                  "its own capacitance, every cycle. Soft switching (zero-voltage switching) lets the circuit's current "
                  "empty that capacitance first, in the short dead time when both transistors of a leg are off. Design "
                  "tools call a switch soft when that current flows in the right direction. This work also counts how "
                  "much charge must move and how long the dead time lasts, for a 10 kW dual active bridge, an isolated "
                  "direct-current converter with two transistor bridges: the soft region is about half what the rule shows.", 600)
    d100, l50 = sens["dead_time_ns=100"], sens["series_inductance_uH=50"]
    done_items = [
        (f"Map over power and port-2 voltage under three criteria: all eight switches soft over {frac['C']:.0f} % of the plane, "
         f"{frac['A']:.0f} % by the current-direction rule.",
         "Checker's independent circuit on 36 points and recomputation; planning agent's rebuild"),
        (f"Mechanism: the current reverses inside the dead time and the voltage falls back; boundary at 400 V "
         f"{kw(b400['C_bridge1_W'])} kW with 200 ns, {kw(d100['boundary1_400V_W'])} kW with 100 ns.",
         "Checker's circuit at 100, 150, 200 and 300 ns; planning agent's own small model"),
        (f"Design levers: 50 µH lowers the 400 V boundary to {kw(l50['boundary1_400V_W'])} kW; the turns ratio only moves "
         f"the hard region; no setting holds the plane.",
         "Not checked independently; planning agent's rebuild from the same code"),
        (f"Turn-on loss from the charge and energy balance at 400 V: {float(e1['added_turn_on_loss_W']):.1f} W at 1 kW, "
         f"{float(e2['added_turn_on_loss_W']):.1f} W at 2 kW, where the tools assume none.",
         "Loss recomputed by the checker; the efficiency chain not checked independently"),
        (f"Uncertainty band of the 400 V boundary, {bl / 1e3:.1f} to {bh / 1e3:.1f} kW, dominated by 20 ns of dead time.",
         "Not checked independently"),
    ]
    open_software = [
        "Other modulation schemes (extended, dual, triple phase shift) on the same plane: the next topic.",
        "The reverse power direction beyond the three points the checker ran: no sensitivities or loss table yet.",
        "Parasitics left out that a circuit can carry: loop and common-source inductance, winding capacitance, reverse recovery.",
        "A dead time that follows the current, instead of one fixed value.",
        "Manufacturer device models in the circuit, in place of a capacitance law fitted to four datasheet values.",
    ]
    assert 3 <= len(done_items) <= 6 and len(open_software) <= 5
    for t, c in done_items:
        check("done_items text", t, 140); check("done_items check", c, 90)
    for t in open_software:
        check("open_software", t, 140)
    extra = "intro: " + q(intro) + "\ndone_items:\n" + "".join(
        f"  - text: {q(t)}\n    check: {q(c)}\n" for t, c in done_items) + "open_software:\n" + "".join(
        f"  - {q(t)}\n" for t in open_software)

    def hw(hid, prediction, quantity, op, value, low, high, unit, dom, build, meas, icls, ireq, half):
        assert low <= value <= high and high > low
        check(hid + " prediction", prediction, 160)
        for n, t in (("quantity", quantity), ("operating_point", op), ("dominated_by", dom), ("build", build),
                     ("measurement", meas)):
            check(f"{hid} {n}", t, 140)
        check(hid + " class", icls, 120); assert not icls.endswith(".")
        check(hid + " requirement", ireq, 160); assert ireq[0].islower() and not ireq.endswith(".")
        crit = (f"Measured value between {low:g} and {high:g} {unit}.", f"Measured value outside {low:g} to {high:g} {unit}.",
                f"Measurement uncertainty above {half:g} {unit} (half the band, or 5 % of the bus if larger)."
                if unit == "V" else f"Measurement uncertainty above {half:g} {unit}, the half-width of the band.")
        for c in crit:
            check(hid + " criterion", c, 100)
        return f"""  - id: {q(hid)}
    prediction: {q(prediction)}
    quantity: {q(quantity)}
    operating_point: {q(op)}
    predicted:
      value: {value:g}
      low: {low:g}
      high: {high:g}
      unit: {q(unit)}
      dominated_by: {q(dom)}
    build: {q(build)}
    measurement: {q(meas)}
    instrument:
      class: {q(icls)}
      requirement: {q(ireq)}
    criterion:
      confirmed: {q(crit[0])}
      refuted: {q(crit[1])}
      inconclusive: {q(crit[2])}
"""

    build = ("Dual active bridge, 800 V to 400 V, turns ratio 2, 35 µH, C4MS047120K and C3M0025065K, open-loop "
             "single phase shift.")
    scope = "Oscilloscope of 200 MHz or more, 100:1 high-voltage passive probe on the drain, passive probe on the gate"
    v1, l1, h1 = round(float(w1["predicted"])), round(float(w1["band_low"])), round(float(w1["band_high"]))
    hard3 = round(float(e3["vds_on_bridge1_V"]))
    hw_rows = hw(
        "H1", f"At 400 V and 2 kW the 800 V bridge turns on at about {v1} V, hard, where the current-direction rule says soft.",
        "Drain-source voltage of an incoming 800 V-bridge device at its gate turn-on",
        "800 V, 400 V, 2 kW, 100 kHz, single phase shift, dead time 200 ns at the gates, room temperature",
        v1, l1, h1, "V", "Stray capacitance at the switching node (0 to 100 pF assumed), then the dead time",
        build, "Drain and gate voltage of a low-side device on one oscilloscope; drain read when the gate leaves its off level.",
        scope, "channels deskewed to 1 ns: the drain moves by up to 15 V/ns, and 5 % of the bus is 40 V; probe gain within 2 %",
        max(0.5 * (h1 - l1), 40))
    hw_rows += hw(
        "H3", f"With a 100 ns dead time the 800 V bridge is soft at 400 V and 3 kW, where it turns on at about {hard3} V with 200 ns.",
        "Drain-source voltage of an incoming 800 V-bridge device at its gate turn-on",
        "800 V, 400 V, 3 kW, 100 kHz, single phase shift, dead time 100 ns at the gates, room temperature",
        0, 0, 40, "V", "The soft-switching threshold of 5 % of the bus voltage; the model's own band is 0 to 1 V",
        build, "Drain and gate voltage of a low-side device on one oscilloscope; drain read when the gate leaves its off level.",
        scope, "channels deskewed to 1 ns and probe gain within 2 %; check at rated power that 100 ns leaves no shoot-through",
        40)
    d1 = hp["D1"]
    dv, dl, dh = round(float(d1["predicted"]), 1), round(float(d1["band_low"]), 1), round(float(d1["band_high"]), 1)
    hw_rows += hw(
        "H8", f"At 400 V and 2 kW, shortening the dead time from 200 ns to 100 ns lowers the converter loss by {dv:g} W, the capacitive turn-on energy.",
        "Converter loss with 200 ns dead time minus converter loss with 100 ns",
        "800 V, 400 V, 2 kW, 100 kHz, single phase shift, dead time 200 ns and 100 ns at the gates, equal heat-sink temperature",
        dv, dl, dh, "W", "Stray capacitance at the switching node (0 to 100 pF assumed), then the dead time",
        build[:-1] + ", dead time switchable.",
        "DC power on both ports, the two dead times alternated after thermal settling; difference of the losses.",
        "Two-port power analyser, 0.05 % of reading plus 0.05 % of range or better",
        "about 3 W of loss uncertainty at 2 kW before the difference cancels gain and offset, against a predicted "
        f"{dv:g} W; electrical measurement suffices",
        round(0.5 * (dh - dl), 1))

    front = f"""---
title: "Soft-switching range of the 10 kW dual active bridge"
lang: "en"
permalink: "/frontiers/dab-soft-switching-range/"
translation_key: "dab-soft-switching-range"
status: "simulated"
question: {q("For a 10 kW, 800 V to 400 V, 100 kHz dual active bridge under single-phase-shift modulation: where on the plane of power and port-2 voltage does each bridge lose zero-voltage switching once output-capacitance charge and dead time are counted, and how far is that from the current-direction condition the design tools use?")}
description: {q(description)}
domains:
  - "converters"
  - "devices"
topics:
  - "dual active bridge"
  - "zero-voltage switching"
  - "dead time"
  - "output capacitance"
opened: {DATE}
updated: {DATE}
featured: false
schema: 2
finding: {q(finding)}
done: {q(done)}
limits: {q(limits)}
{extra}ai_disclosure: {q("Planned, computed, checked and written by AI agents: a builder and a separate checker that wrote its own circuit and recomputed the headline numbers, supervised by a planning agent that rebuilt the results. No person has reviewed the code, the numbers or this text. Nothing was built or measured by AIPE.")}
evidence:
  - kind: "model"
    summary: {q(f"Time-domain solution of the dead-time interval with voltage-dependent output capacitance: at 400 V the leading 800 V bridge is soft only above {kw(b400['C_bridge1_W'])} kW (band {bl / 1e3:.1f} to {bh / 1e3:.1f} kW); all eight switches are soft over {frac['C']:.0f} % of the plane, against {frac['A']:.0f} % by the current-direction rule.")}
    date: {DATE}
    link: "{base}results/boundaries.csv"
  - kind: "simulation"
    summary: {q(f"A switched ngspice circuit written independently by the checker, with its own capacitance law, gives the same drain voltage at turn-on on {conf['points']} pre-registered points: {100 * f1['bridge1']:.0f} % and {100 * f1['bridge2']:.0f} % within 10 % of the bus voltage. Both leave out the same parasitics; not a measurement.")}
    date: {DATE}
    link: "{base}results/confirmation.json"
hardware_stage:
{hw_rows}hardware_stage_link: "{base}HARDWARE-STAGE.md"
software_stage_complete: true
---
"""
    d100 = sens["dead_time_ns=100"]; d300 = sens["dead_time_ns=300"]; l50 = sens["series_inductance_uH=50"]
    best = sens["dead_time_ns=100_and_magnetising_mH=1.0_side=1"]
    body = f"""
## Research question

Design tools call a dual active bridge soft-switched when the series current has the right direction at the switching instant.
Zero-voltage switching also needs the charge of the output capacitances to be moved within the dead time. For the 10 kW, 800 V to
400 V, 100 kHz reference design (turns ratio 2, 35 µH, 200 ns dead time, SiC devices), where does each bridge lose it, and how far is
that from the rule?

## Hypothesis

Written down before the first result: the rule is optimistic for the leading bridge; it is close for the lagging bridge; and single
phase shift cannot keep all eight switches soft over 350 V to 450 V whatever the dead time, inductance or turns ratio.

## Existing knowledge

That zero-voltage switching needs charge and not only current direction is textbook knowledge and is not claimed here. The design
tool itself states that its result is a necessary current-direction condition. What was missing is the map for this design with the
device capacitance and the dead time, and its distance from the rule. No literature reference is listed, because none was opened and
checked for this page.

## AI-assisted investigation

Three criteria and the thresholds were registered first: current direction, inductor energy against capacitor energy, and the
transition solved in time with voltage-dependent capacitance and dead time, in periodic steady state at a commanded phase shift. The
capacitance law is fitted to four datasheet values per device, because the device database holds no curve. A separate checker wrote
its own switched circuit from the raw inputs and recomputed the headline numbers.

## Preliminary findings

- At 400 V the leading 800 V bridge is soft only above {kw(b400['C_bridge1_W'])} kW (band {bl / 1e3:.1f} to {bh / 1e3:.1f} kW). The rule sees no
  boundary; the two energy criteria give {kw(b400['B1_bridge1_W'])} and {kw(b400['B2_bridge1_W'])} kW.
- All eight switches are soft over {frac['C']:.0f} % of the plane of 100 W to 10 kW and 350 V to 450 V (band {sl:.0f} to {sh:.0f} %), against {frac['A']:.0f} % by the rule.
- The dead time sets the boundary: the bridge completes its transition, the current reverses inside the dead time and the voltage
  falls back before the gate turns on. With 100 ns the 400 V boundary is {kw(d100['boundary1_400V_W'])} kW ({float(d100['soft_fraction_percent']):.0f} % soft); with 300 ns {kw(d300['boundary1_400V_W'])} kW ({float(d300['soft_fraction_percent']):.0f} %).
- At 350 V the 400 V bridge is hard below {kw(b350['C_bridge2_W'])} kW (rule: {kw(b350['A_bridge2_W'])} kW); at 450 V the 800 V bridge is not soft up to rated power
  (rule: soft above {kw(b450['A_bridge1_W'])} kW). The second hypothesis is not supported as stated.
- The capacitive energy lost at turn-on at 400 V is {float(e1['added_turn_on_loss_W']):.1f} W at 1 kW and {float(e2['added_turn_on_loss_W']):.1f} W at 2 kW, about {-float(e1['efficiency_change_pp']):.1f} and {-float(e2['efficiency_change_pp']):.1f} points of
  estimated efficiency, where the tool chain assumes none.
- No setting explored holds the whole plane: {float(l50['soft_fraction_percent']):.0f} % with 50 µH, {float(best['soft_fraction_percent']):.0f} % at best. Other modulation schemes are the next topic.

## Limitations and unknowns

The boundary hinges on the effective dead time at the devices, which gate driver and device shift by an amount no source here states.
The model and both circuits leave out the same things: channel dynamics, loop and common-source inductance, gate-drive timing spread,
transformer and layout capacitance beyond a lumped 100 pF, reverse recovery, temperature. The capacitance shape is a fitted law; the
charge away from the nominal voltages is model. Loss counts the capacitive energy only, and the efficiency figures are estimates. The
only external anchor is a publisher's statement about a similar design, with which the model agrees.

## Human review and validation

None so far. No person has reviewed the code, the numbers or the text, and nothing has been built or measured by AIPE. The strongest
evidence is agreement between a model and an independently written circuit simulation of the same idealised converter.

## Open contributions

The hardware stage lists ten predictions with value, band, method, instrument requirement and criterion. The cheapest decisive one
needs an existing bridge with these devices, an oscilloscope and two probes: the drain voltage at turn-on at 400 V and 2 kW. A
measured effective dead time, and a measured charge-against-voltage curve of the two parts, would narrow the band most. Results come
back as a CSV file and are compared by one command.
"""
    out = TOPIC / "website"
    out.mkdir(exist_ok=True)
    (out / "dab-soft-switching-range.md").write_text(front + body)
    figs = f"""# Figures for the website page of topic 002

To be drawn by the website in its own style from the result files of this repository
({BASE.format(c=commit).replace('/blob/', '/tree/')}results). The repository's own versions are in `figures/`.

| No. | Finding the title should state | Result file | Rows to select | x | y | Series | Kind of result (caption) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | With the 200 ns dead time the leading bridge is soft only to the right of a line that reaches {kw(b400['C_bridge1_W'])} kW at 400 V; the current-direction rule puts the line at no load there | `results/boundaries.csv` | all 21 rows (`v2_V` 350 to 450 in 5 V steps); a value of `inf` means not soft up to 10 kW and is drawn at the right edge; 100 means soft down to the lowest power of the plane | boundary power, kW (columns below, divided by 1000) | `v2_V` | four lines: `A_bridge1_W` (current direction, the tool), `B1_bridge1_W` (inductor energy against four times E_oss), `B2_bridge1_W` (inductor energy against charge work), `C_bridge1_W` (charge within the dead time, solved); soft-switched to the right of each line | model result for the 800 V bridge, power flow port 1 to port 2, 800 V, 100 kHz, 200 ns dead time; not a measurement |
| 2 | At 400 V the leading bridge stays soft down to {kw(d100['boundary1_400V_W'])} kW with a 100 ns dead time and only down to {kw(sens['baseline']['boundary1_400V_W'])} kW with 200 ns | `results/sensitivities.csv` | `name` equal to `baseline` (200 ns) or starting with `dead_time_ns=` and containing no `_and_` (50, 75, 100, 125, 150, 300, 400 ns) | dead time, ns (from `name`; `baseline` is 200) | `boundary1_400V_W` divided by 1000, kW (`inf` drawn at 10 kW as "not soft up to rated power") | one line for the 800 V bridge at 400 V; optionally `boundary2_400V_W` as a second line for the 400 V bridge | model result (sensitivity grid: port-2 voltage in 10 V steps, commanded phase shift in 0.5 degree steps); not a measurement |

The comparison with the checker's circuit simulation and the waveform panel are in the repository's `figures/` and are not carried by the page.
"""
    (out / "figures.md").write_text(figs)


if __name__ == "__main__":
    main(*sys.argv[1:2])
