---
title: "Voltage from Earth's rotation through its own magnetic field"
lang: "en"
permalink: "/frontiers/earth-rotation-voltage/"
translation_key: "earth-rotation-voltage"
status: "simulated"
question: "A hollow ferrite rod at rest in a laboratory is reported to give a steady 17 microvolts because the Earth carries it through its magnetic field. What does Maxwell's theory give for it, and which unnoticed errors could give the published pattern?"
description: "A published 17 µV from Earth's rotation, recalculated from Maxwell's theory and its open data refitted."
domains:
  - "magnetics"
topics:
  - "geomagnetic field"
  - "electromagnetic induction"
  - "MnZn ferrite"
  - "Seebeck effect"
opened: 2026-12-29
updated: 2026-12-29
featured: false
schema: 2
finding: "Standard theory gives no voltage, so the published one is unexplained. Of twelve errors we tested, ten cannot give its pattern in the ranges assumed; two remain open."
done: "Registered questions, thresholds and the wording of the conclusions; solved the moving rod with its meter by two methods without common code, with a test case that must give a voltage as control; refitted the authors' open data; tested twelve error mechanisms against the whole published pattern; wrote five experiments."
limits: "Most ranges in the error analysis are our judgement, and 'excluded' depends on them. The open data hold binned points, not single runs. The calculation uses a cross-section and linear ferrite; a one-page proof covers the rest. We have not asked the authors. Nothing was measured by AIPE. Not reviewed by a person."
intro: "Move a wire through a magnetic field and a voltage appears. The Earth carries everything on it through its own field at hundreds of metres per second, so could a device at rest on a table draw power from that? The usual answer is no: the leads and the meter move along, and all voltages cancel. In 2025 a paper reported that a hollow ferrite rod escapes this and gives 17 millionths of a volt. We calculated the case, refitted the published data and looked for errors that could imitate the signal."
done_items:
  - text: "The device gives zero: below 0.0001 µV by two methods, against 17.3 µV measured. The same solvers give 8.6 mV in a test case that must give a voltage: material sliding through a magnetic shape held at rest."
    check: "Second method written by a separate checker; one-page proof"
  - text: "The published formula solves its equation inside the wall but does not match the field at the wall's surfaces; matched, the result is 0.00007 µV, not 13.6 µV."
    check: "Planning agent's own calculation"
  - text: "Refit of the open data: 16.7 µV reverses with the rod (95 % interval 14.0 to 19.0)."
    check: "Planning agent's own fit"
  - text: "The solid control rod is not at zero at 90° and 270° (-6.5 and -9.0 µV)."
    check: "Planning agent's own fit"
  - text: "Twelve error mechanisms: ten excluded in the ranges assumed, two remain open."
    check: "Second mill by the checker: pending"
open_software:
  - "Better-founded ranges for how probes and clips couple to rod and air; no open source could be read for this work."
  - "A strongly uneven temperature profile along the rod, beyond one local spot."
  - "The 2016 theory paper and the 2018 null experiment have not been read, only what others say of them."
ai_disclosure: "Planned, computed, checked and written by AI agents: a builder, a separate checker with its own code, and a planning agent that recomputed key numbers. No person has reviewed the code, the numbers or this text. Nothing was built or measured by AIPE."
evidence:
  - kind: "model"
    summary: "Two solvers without common code, containing diffusion and leaving the current free, give zero for rod, leads and meter moving together (largest value 0.000012 µV), and 8.6 mV for material sliding through a magnetic shape at rest."
    date: 2026-12-29
    link: "https://github.com/FulongLi/AIPE-Research/blob/d081ec60bffebe88c4e848c8fa6b1ff735659dce/topics/003-earth-rotation-emf/results/q1_verdict.json"
  - kind: "model"
    summary: "Refit of the authors' open measurements (doi 10.5281/zenodo.14676436, CC BY 4.0): reversing voltage 16.7 µV, 95 % interval 14.0 to 19.0; solid control rod off zero at 90° and 270°."
    date: 2026-12-29
    link: "https://github.com/FulongLi/AIPE-Research/blob/d081ec60bffebe88c4e848c8fa6b1ff735659dce/topics/003-earth-rotation-emf/results/q2_refit.json"
hardware_stage:
  - id: "H1"
    prediction: "With the axis level and north-south no voltage reverses; the published formula gives 11.5 µV."
    quantity: "Half the difference of the voltage at equal contact temperatures, the two directions"
    operating_point: "Axis level, north-south; field 45 µT dipping 57.5°"
    predicted:
      value: 0
      low: -2
      high: 2
      unit: "µV"
      dominated_by: "Temperature difference of the two contacts"
    build: "MnZn ferrite tube, 30 cm long, 20 mm outside, 12 mm bore; copper bands as contacts with temperature sensors in them; wooden mount."
    measurement: "Voltage against the temperature difference of the two contacts, offset by line fit; at least five runs per position on different days."
    instrument:
      class: "Nanovoltmeter, 0.1 µV resolution, input 10 MΩ or more"
      requirement: "offset below 0.3 µV by swapping leads; contact temperatures compared to 2 mK, since 1 mK gives 0.4 µV"
    criterion:
      confirmed: "Within ±2 µV, widened by the measurement uncertainty."
      refuted: "Outside ±2 µV, widened by the measurement uncertainty."
      inconclusive: "Measurement uncertainty above 2 µV."
  - id: "H2"
    prediction: "With the axis inclined 32.5° east-west no voltage reverses; the formula gives 1.4 µV, a vertical temperature gradient would keep its full effect. Zero here does not speak against the formula; H1 and H2 decide together."
    quantity: "Half the difference, east end up minus west end up"
    operating_point: "Axis in the east-west vertical plane, inclined 32.5°"
    predicted:
      value: 0
      low: -2
      high: 2
      unit: "µV"
      dominated_by: "Temperature difference of the two contacts"
    build: "The same tube and mount as H1."
    measurement: "Voltage against the temperature difference of the two contacts, offset by line fit; at least five runs per position on different days."
    instrument:
      class: "Nanovoltmeter, 0.1 µV resolution, input 10 MΩ or more"
      requirement: "offset below 0.3 µV by swapping leads; contact temperatures compared to 2 mK, since 1 mK gives 0.4 µV"
    criterion:
      confirmed: "Within ±2 µV, widened by the measurement uncertainty."
      refuted: "Outside ±2 µV, widened by the measurement uncertainty."
      inconclusive: "Measurement uncertainty above 2 µV."
  - id: "H4"
    prediction: "With the bore widened to 16 mm, in a stirred bath, no voltage reverses; the formula gives 39 µV."
    quantity: "Half the difference, 180° minus 0°"
    operating_point: "Published orientation, stirred insulating oil, contacts equal to 5 mK"
    predicted:
      value: 0
      low: -1
      high: 1
      unit: "µV"
      dominated_by: "Temperature difference of the two contacts"
    build: "The same tube drilled to a 2 mm wall; plastic tank of 40 cm."
    measurement: "Voltage against the temperature difference of the two contacts, offset by line fit; at least five runs per position on different days."
    instrument:
      class: "Nanovoltmeter, 0.1 µV resolution, input 10 MΩ or more"
      requirement: "offset below 0.3 µV by swapping leads; contact temperatures compared to 2 mK, since 1 mK gives 0.4 µV"
    criterion:
      confirmed: "Within ±1 µV, widened by the measurement uncertainty."
      refuted: "Outside ±1 µV, widened by the measurement uncertainty."
      inconclusive: "Measurement uncertainty above 1 µV."
---

## Research question

A hollow rod of manganese-zinc ferrite, 30 cm long and 2 cm thick, lies at rest in a laboratory. Its ends are joined to a
voltmeter. A paper of 2025 reports 17.3 ± 1.5 µV and 25.4 ± 1.5 nA that change sign when the rod is turned round, and explains
them by the Earth's rotation through its own field. What does Maxwell's theory give for this arrangement? And which errors could
give the same picture?

## Hypothesis

Written down before the first result: we expected zero from the theory, and said so. Either side could lose. The control was a
case that does give a voltage, so that a zero could not come from a blind solver.

## Existing knowledge

That such a device gives nothing was argued in 2017 and again in a comment of 2026. The authors replied that in poorly conducting
ferrite the field diffuses relative to the rod, so that a current can survive. They agree on zero for a solid rod and for good
conductors. Our calculation contains this diffusion and does not fix the current beforehand. The comment and the reply were read by
the planning agent from copies supplied by the owner of the repository.

- Phys. Rev. Research 7, 013285 (2025), doi 10.1103/PhysRevResearch.7.013285: the experiment.
- arXiv 1712.04283: the first refutation of the theory.
- Phys. Rev. Research 8, 028001 and 028002 (2026), doi 10.1103/6qlw-cjr2 and 10.1103/fwtw-h9xd: comment and reply.

## AI-assisted investigation

Two solvers were written separately, one with series, one with finite elements. Both follow the rod, its return lead and the meter
from a wrong starting field until the field settles. The authors' open data were refitted with errors in both variables. Twelve
error mechanisms were then drawn 100,000 times each from assumed ranges and had to meet the whole published pattern at once.

## Preliminary findings

- **Zero from the theory.** In the wall two effects of 8.4 tesla per second each cancel; the diffusion dies out. In the laboratory the
  reason is short: nothing changes with time there, so no voltage is induced round a closed circuit.
- **The formula.** It solves its equation inside the wall but does not match the field at the surfaces. Matched, the result is
  0.00007 µV.
- **The signal is in the data,** 16.7 µV by our fit. But the solid control rod is off zero in two positions, and voltage and current
  give two different resistances, 1063 and 752 Ω, which we cannot explain. In the deposited file for the current figure the series
  at 270° and 90° are identical; the published figure shows two different series. We left the 270° current series out.
- **The obvious suspect.** In the two positions with a signal the rod is inclined and one end is 15 cm higher. A vertical temperature
  difference in the room has the same pattern, and 0.041 K is enough. The authors correct for temperature. Most errors of
  that correction cannot give the whole pattern in the ranges we assumed. One remains open: a probe that reads partly air, if it
  was coupled differently on the hollow and the solid rod.
- **Power.** The published rod gives at best 0.1 millionth of a millionth of a watt. Even if the formula held, a cubic metre of the
  best ferrite tubes we computed would give 2 milliwatts. It would not be an energy source.

## Limitations and unknowns

A zero from the theory does not say what was measured. The error ranges are mostly our judgement. The open data hold averaged points
and no single runs, so drifts between runs cannot be seen. The calculation treats the ferrite as linear and even.

## Human review and validation

None so far. No person has reviewed the code, the numbers or the text, and AIPE has measured nothing.

## Open contributions

One rod decides most of it, turned to two new positions. Level and north-south, the formula still gives 11.5 µV while a vertical
temperature difference drops out. Inclined and east-west, the formula gives 1.4 µV while the temperature difference stays. The
hardware stage in the repository gives sizes, instruments and criteria, and one command compares the results.
