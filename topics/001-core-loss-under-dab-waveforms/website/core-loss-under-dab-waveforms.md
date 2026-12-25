---
title: "Core loss under dual-active-bridge flux waveforms"
question: "How far are the Steinmetz equation and iGSE, as a converter design tool uses them, from measured core loss under the flux waveforms of a dual active bridge, and does the error move the transformer design of a 10 kW reference converter?"
status: "compared-with-open-data"
schema: 2
finding: "With measured loss in place of iGSE the design tool selects the same core and turns for the 10 kW transformer and the total loss changes by at most 3.7 %; the model is far off only for a cold core (+38 % at 25 degC) and has no term for DC bias."
done: "Compared the design tool's Steinmetz and iGSE loss with 142871 measured rows for N87 and nine more ferrites; held out the 85 to 120 kHz band; reran the 10 kW transformer design with measured loss; fitted and tested one DC-bias correction; an independent checker recomputed the headline numbers; wrote five hardware predictions."
limits: "One small toroid per material: nothing here is agreement with a built E-core transformer. No data above 90 degC; the published design is at 100 degC. Three-slope flux is not covered. DC bias is covered at the design flux only up to 15 A/m. Copper loss and temperature rise are the tool's unvalidated estimates. Not reviewed by a person."
evidence:
  - kind: "open-data-comparison"
    data_set: "Princeton MagNet packaged scalar core-loss databases (N87 and nine more ferrites)"
    source: "PrincetonUniversity/magnet, commit 8a6892e91ac622e42f8b9182a6dfe9094ceea97a, read through AIPE Magnetics Database 0.5.0 (record measurement.princeton-magnet-n87-core-loss)"
    licence: "MIT"
    link: "https://github.com/FulongLi/AIPE-Research/tree/9a6c9546a75971d67a5f3fe10da57826f1aa9511/topics/001-core-loss-under-dab-waveforms/results"
    note: "Third-party measurements on one toroid per material; marked by the database as unreviewed by AIPE."
  - kind: "model"
    description: "Design rerun: analytical single-phase-shift model (AIPE Electrical Design 0.6.0) into the waveform-informed transformer design (AIPE Magnetics Design 0.8.0), once with its iGSE and once with loss read from the measured table"
    link: "https://github.com/FulongLi/AIPE-Research/tree/9a6c9546a75971d67a5f3fe10da57826f1aa9511/topics/001-core-loss-under-dab-waveforms/results/design_consequence.json"
hardware_stage:
  - id: "H1"
    prediction: "At no load and with the core at 25 degC the core loss of the wound E 70/33/32 is 33.9 W, as the toroid table says, and not the 46.6 W of the shipped iGSE."
    quantity: "core loss"
    operating_point: "100 kHz, 0.146 T, 50 % triangle, zero bias, core at 25 degC"
    predicted:
      value: 33.9
      low: 27.1
      high: 40.7
      unit: "W"
      dominated_by: "transfer from the toroid specimen of the table to the E core (shape, lot); assumed, not derived"
    build: "the published transformer, AIPE-Workflows tag `v0.5.1` (commit `e0d11fb5dc48f56d6843c7e042d74b1f6ca423d8`, `examples/dab-10kw/results-linux/tasks/magnetics-transformer-design/magnetics-design-result.json`): core set E 70/33/32 in N87, ungapped, 20 primary and 10 secondary turns; thin wire is enough, the secondary stays open. One full bridge on the primary at 800 V DC, 100 kHz, 50 % duty (or 400 V on the 10-turn winding), series blocking capacitor."
    measurement: "two-winding B-H loop: voltage of the open winding times current of the driven winding, averaged over the cycle, with the transformer at no load"
    instrument:
      class: "oscilloscope of at least 200 MHz with a high-voltage differential probe and a coaxial shunt or current probe of at least 50 MHz each, deskewed"
      requirement: "5 % of the loss. The magnetising branch draws about 236 VA (peak magnetising current 0.51 A, tool estimate of 3.9 mH), power factor about 0.14; a channel skew of 2 ns shifts the result by about 0.3 W (0.9 %). The effect to resolve, table against model, is +37 %: an electrical measurement is enough, calorimetry is not needed."
    criterion:
      confirmed: "measured value inside 27.1 to 40.7"
      refuted: "measured value outside that band"
      inconclusive: "measurement uncertainty wider than the band (half-width 6.8)"
  - id: "H2"
    prediction: "The core loss at 25 degC is 1.87 times the core loss at 90 degC (shipped iGSE: 2.66)."
    quantity: "ratio of core loss at 25 degC to core loss at 90 degC"
    operating_point: "100 kHz, 0.146 T, 50 % triangle, zero bias"
    predicted:
      value: 1.87
      low: 1.68
      high: 2.05
      unit: "1"
      dominated_by: "temperature non-uniformity of a large core and lot variation of the temperature of minimum loss; assumed"
    build: "As H1, in a thermal chamber or oil bath. The transformer is the one of H1."
    measurement: "two-winding B-H loop: voltage of the open winding times current of the driven winding, averaged over the cycle, with the transformer at no load, ratio of the two temperatures"
    instrument:
      class: "oscilloscope of at least 200 MHz with a high-voltage differential probe and a coaxial shunt or current probe of at least 50 MHz each, deskewed"
      requirement: "3 % of the ratio; probe gain errors cancel. At 90 degC the power factor is about 0.08, so 2 % needs a skew below 2.4 ns; verify the deskew on a non-inductive load. The two candidate values differ by +42 %."
    criterion:
      confirmed: "measured value inside 1.68 to 2.05"
      refuted: "measured value outside that band"
      inconclusive: "measurement uncertainty wider than the band (half-width 0.19)"
  - id: "H3"
    prediction: "At no load and with the core at 90 degC the core loss is 18.2 W."
    quantity: "core loss"
    operating_point: "100 kHz, 0.146 T, 50 % triangle, zero bias, core at 90 degC"
    predicted:
      value: 18.2
      low: 14.5
      high: 21.8
      unit: "W"
      dominated_by: "transfer from the toroid specimen of the table to the E core (shape, lot); assumed, not derived"
    build: "As H2. The transformer is the one of H1."
    measurement: "calorimetry of the transformer at no load (or the two-winding B-H loop if the skew requirement of H2 is shown to be met)"
    instrument:
      class: "closed calorimeter or steady-state substitution with DC heating, resolving 1 W"
      requirement: "5 % of 18 W. This row tests the transfer from the toroid to the E core only: the table (18.2 W) and the shipped iGSE (17.6 W) both lie inside the band and cannot be told apart by it."
    criterion:
      confirmed: "measured value inside 14.5 to 21.8"
      refuted: "measured value outside that band"
      inconclusive: "measurement uncertainty wider than the band (half-width 3.6)"
  - id: "H4"
    prediction: "A DC field of 15 A/m in the ferrite raises the core loss at 25 degC by 20 %; the model has no such term."
    quantity: "ratio of core loss with 15 A/m DC field in the ferrite to core loss without"
    operating_point: "100 kHz, 0.146 T, 50 % triangle, core at 25 degC"
    predicted:
      value: 1.2
      low: 1.13
      high: 1.27
      unit: "1"
      dominated_by: "knowledge of the DC field inside the ferrite of a mated E core (residual gap); assumed"
    build: "As H1, with a DC current source feeding a third winding through a choke. 15 A/m is 2.2 ampere-turns for an ideal ungapped core (0.11 A in 20 turns); with a residual mating gap more, by the ratio of material to effective permeability (tool estimate 2200 / 1698). Measure the small-signal inductance of the mated set first and scale the DC ampere-turns by it. The transformer is the one of H1."
    measurement: "two-winding B-H loop: voltage of the open winding times current of the driven winding, averaged over the cycle, with the transformer at no load, ratio with and without bias"
    instrument:
      class: "oscilloscope of at least 200 MHz with a high-voltage differential probe and a coaxial shunt or current probe of at least 50 MHz each, deskewed; DC current source with 1 % accuracy"
      requirement: "3 % of the ratio against a predicted rise of 20 %. Interpolated from the table under a quadratic rise, the loss is 10 % up at about 1.6 ampere-turns at 25 degC and 2.0 at 90 degC (ungapped)."
    criterion:
      confirmed: "measured value inside 1.13 to 1.27"
      refuted: "measured value outside that band"
      inconclusive: "measurement uncertainty wider than the band (half-width 0.07)"
  - id: "H5"
    prediction: "With a flat dwell of 0.2 of the period the core loss at 90 degC is 1.34 times that of the triangle of equal amplitude (shipped iGSE: 1.24). Relevant only if the leakage is integrated into the transformer."
    quantity: "ratio of core loss with flat dwell fraction 0.2 to core loss of the triangle of equal amplitude"
    operating_point: "100 kHz, 0.146 T, zero bias, core at 90 degC"
    predicted:
      value: 1.34
      low: 1.28
      high: 1.41
      unit: "1"
      dominated_by: "lot variation of the relaxation behaviour; assumed"
    build: "As H2, driven by a full bridge with phase-shifted legs (voltage +V, 0, -V, 0) and the DC link raised by 1 / 0.8 to keep the amplitude. The transformer is the one of H1."
    measurement: "calorimetry at no load, ratio of the two waveforms at equal amplitude and temperature"
    instrument:
      class: "closed calorimeter or steady-state substitution with DC heating, resolving 0.5 W"
      requirement: "3 % of the ratio; the two candidate values differ by -8 %, the smallest effect of the five, and the stepped voltage makes the electrical method more exposed to skew."
    criterion:
      confirmed: "measured value inside 1.28 to 1.41"
      refuted: "measured value outside that band"
      inconclusive: "measurement uncertainty wider than the band (half-width 0.07)"
software_stage_complete: true
ai_disclosure: "Planned, computed, checked and written by AI agents: a builder and a separate checker that recomputed the headline numbers with its own code, supervised by a planning agent that rebuilt the results. No person has reviewed the code, the numbers or this text. Nothing was built or measured by AIPE."
---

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

- At 90 degC, the highest temperature the data cover, the design is unchanged: E 70/33/32 with 21 : 10 turns either way; total loss
  +1.1 % at the design temperature and -3.7 % at the estimated operating temperatures; hot-spot rise -0.8 K.
- At the design point the median error of the shipped iGSE is +38 % / +21 % / +10 % / -3 % at 25 / 50 / 70 / 90 degC.
  The first hypothesis is inconclusive by its own rule (17 to 18 rows per temperature, 20 required).
- A DC bias of 15 A/m raises the measured loss at the design point to 1.13 to 1.23 times the zero-bias value. The model has no such term.
- With flat dwell (leakage integrated in the transformer) iGSE falls behind: median -30 % / -29 % / -20 % / -8 % at a dwell fraction of 0.8.
- The two-parameter bias correction passes the held-out test for N87 (16.7 % against 29.2 % for the baseline) but does not
  help at the design point (14.4 % against 11.5 %).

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
