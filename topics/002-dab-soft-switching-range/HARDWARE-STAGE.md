# Hardware stage (to be validated): 002 Soft-switching range of the 10 kW dual active bridge

Nothing in this topic has been built or measured by AIPE. This file hands the
open part over. Rows are ordered so that the cheapest decisive experiment comes
first: waveforms at one voltage and two powers, then the dead-time change, then
the voltage extremes, then loss.

All predictions are for the reference design as in `claims.md` (800 V port 1,
turns ratio 2, 35 µH, 5.18 mH, 100 kHz, single phase shift, C4MS047120K and
C3M0025065K), power flow from port 1 to port 2, at a set port power. Values and
bands are in `results/hardware_predictions.csv` (commit `291af71`), produced by
`src/hardware_predictions.py`. The band is the envelope of the model over
output charge ±20 %, dead time ±20 ns, series inductance ±5 %, 100 pF stray
capacitance per switching node and the capacitance forms. "Dead time" in every
row is the interval during which both devices of a leg are off, measured at
the gates of the devices, not the value written into the controller.

## Predictions to test

| Id | Quantity | Operating point | Predicted value | Band | What dominates the band |
| --- | --- | --- | --- | --- | --- |
| W1-a | Drain-source voltage of an incoming 800 V-bridge device at its gate turn-on | 400 V, 2.0 kW, 200 ns | 757 V (hard; the current-direction rule says soft) | 504 to 800 V | stray capacitance at the node |
| W2-a | same | 400 V, 7.5 kW, 200 ns | 0 V (soft) | 0 to 0 V | none |
| W3-a | same | 400 V, 4.0 kW, 200 ns | 288 V | 90 to 611 V | dead time |
| W4-a | same | 400 V, 2.0 kW, 100 ns | 77 V | 35 to 207 V | stray capacitance |
| W5-a | same | 400 V, 3.0 kW, 100 ns | 0 V | 0 to 1 V | dead time |
| W6-b | Drain-source voltage of an incoming 400 V-bridge device at its gate turn-on | 350 V, 5.0 kW, 200 ns | 337 V (hard; the current-direction rule says soft above 4.5 kW) | 318 to 347 V | series inductance |
| W7-b | same | 350 V, 7.5 kW, 200 ns | 0 V | 0 to 0 V | none |
| W8-a | Drain-source voltage of an incoming 800 V-bridge device at its gate turn-on | 450 V, 7.5 kW, 200 ns | 784 V (hard; the current-direction rule says soft above 5.4 kW) | 530 to 800 V | stray capacitance |
| W9-a | same | 450 V, 10 kW, 200 ns | 86 V | 19 to 283 V | dead time |
| D1 | Converter loss at 200 ns minus loss at 100 ns, same operating point | 400 V, 2.0 kW | 26.6 W | 11.5 to 34.1 W | stray capacitance |
| D2 | same | 400 V, 3.0 kW | 15.7 W | 4.5 to 33.6 W | dead time |

Rows W3-a, W4-a and W9-a sit on the steep part of the boundary; their bands are
wide and they decide little. They are listed because they show where the
boundary is, once W1, W2, W6 and W8 have decided whether the model is right at
all.

## Experiments

### E1. Drain and gate waveforms at 400 V (tests W1-a, W2-a, then W3-a)

- **Device under test:** a dual active bridge with the reference design's
  parameters and devices. No AIPE board exists; the power-stage boards of the
  reference design are unfinished (AIPE-Workflows v0.5.1, `examples/dab-10kw`,
  commit `e0d11fb`, where the board gate reads fail). Any 800 V to 400 V bridge
  with these two devices, 35 µH ± 5 % and a turns ratio of 2 serves, if its
  series inductance, magnetising inductance and the capacitance at the
  switching nodes are measured and reported. Open-loop single phase shift, set
  by port power; port 2 held at 400 V by a source-sink or an electronic load in
  constant-voltage mode.
- **Measurement:** drain-source and gate-source voltage of one low-side device
  of each leg of the 800 V bridge (ground-referenced on that bridge, so no
  isolated probe is needed), on one oscilloscope. What the edge demands: the
  model's rising edge takes some 20 ns at 6.9 kW and the fall-back moves the
  drain by several volts per nanosecond (`results/waveform_examples.json`), so
  40 V (5 % of bus) corresponds to a few nanoseconds.
  Needed: oscilloscope and probes of at least 200 MHz, 1 GS/s or more; a 100:1
  high-voltage passive probe (1 kV class, 300 MHz class) on the drain with a
  spring ground; a low-capacitance passive probe on the gate at the device
  pins; the two channels deskewed to 1 ns or better on a common edge; the
  drain probe's attenuation checked at DC against the bus voltmeter (2 % of
  800 V is 16 V, well inside the bands). A high-side device may be added with
  an optically isolated probe (common-mode rejection of 60 dB or better at
  50 MHz); a conventional high-voltage differential probe does not resolve a
  15 V gate signal on an 800 V edge of this speed and is not acceptable for
  the gate. The reading is the drain-source voltage at the instant the gate
  voltage leaves its off level.
- **Effective dead time:** measure it at the gates of the two devices of a leg
  (off level left to off level left), at each operating point. If it is not
  within 200 ns ± 20 ns, adjust the controller value until it is, or report
  it; the comparison is then rerun with the measured value (see "Returning
  results").
- **Test matrix:** 400 V; 2.0 kW, 7.5 kW, 4.0 kW; heat sink at room
  temperature and once at the operating temperature; three captures each.
  Nuisance variables to record: effective dead time, probe deskew, bus
  voltages, the measured inductances and node capacitance.
- **Acceptance criterion:** each row confirmed if the measured value lies
  inside its band widened by the measurement uncertainty; refuted if outside;
  inconclusive if the measurement uncertainty exceeds half the band width or
  5 % of the bus voltage, whichever is larger. The model is refuted for this
  design if W1-a reads below 504 V minus the uncertainty (in particular if the
  device turns on at zero voltage there, as the current-direction rule says),
  or if W2-a is not soft.
- **Rough cost and time, safety:** an existing bridge, one oscilloscope, two
  probes; one day. 800 V DC and 10 kW: enclosure, discharge of the DC links
  before probing, probes rated for the bus voltage with their derating over
  frequency observed.

### E2. The same waveforms with a 100 ns dead time (tests W4-a, W5-a)

- **Device under test and measurement:** as E1, with the effective dead time
  set to 100 ns ± 10 ns. Check first, at rated power, that 100 ns leaves no
  shoot-through with the gate driver in use.
- **Test matrix:** 400 V; 2.0 kW and 3.0 kW; three captures each.
- **Acceptance criterion:** as E1. The design consequence (shorter dead time
  restores soft switching between about 2 kW and 5 kW at 400 V) is confirmed
  if W5-a is soft and W1-a is hard on the same hardware.
- **Cost:** an hour on the set-up of E1.

### E3. The voltage extremes (tests W6-b, W7-b, W8-a, W9-a)

- **Measurement:** as E1; for W6-b and W7-b the probes move to a low-side
  device of the 400 V bridge (ground-referenced on that bridge; a 500 V class
  probe suffices; 5 % of bus is 17.5 V, so deskew to 1 ns is needed there as
  well).
- **Test matrix:** 350 V at 5.0 kW and 7.5 kW; 450 V at 7.5 kW and 10 kW.
- **Acceptance criterion:** as E1. The points that separate the model from the
  current-direction rule are W6-b and W8-a: the rule says soft at both, the
  model says hard.
- **Cost:** half a day on the set-up of E1. At 450 V and 10 kW the port-2
  current is 22 A and the port-1 current 12.5 A; within the reference design's
  ratings.

### E4. Loss difference between two dead times (tests D1, D2)

- **Measurement:** port powers with a power analyser, DC on both ports; the
  quantity is the change of loss when only the dead time is changed from
  200 ns to 100 ns at the same port-2 power and voltages, so that gain and
  offset errors of the analyser largely cancel. Is electrical measurement
  enough? At 2 kW the predicted difference is 26.6 W, 1.3 % of the power; an
  analyser of the 0.05 % of reading plus 0.05 % of range class resolves about
  3 W of loss at this level without the differential method and better with
  it, so electrical measurement suffices for D1 and D2. It does not suffice at
  4 kW and above, where the predicted turn-on loss is 4 W (0.7 to 14 W) on a
  loss of about 49 W (`results/efficiency.csv`) and a power of 4 kW; that would need a calorimetric
  measurement or a calibrated heat-sink temperature rise, and it decides
  nothing that the waveforms have not decided. No efficiency point above 3 kW
  is therefore requested.
- **Test matrix:** 400 V; 2.0 kW and 3.0 kW; dead time 200 ns and 100 ns
  alternated three times each after thermal settling; heat-sink temperature
  recorded and held, because the on-resistance, and with it the conduction
  loss, moves with temperature.
- **Acceptance criterion:** D1 and D2 confirmed inside their bands widened by
  the measurement uncertainty, refuted outside, inconclusive if the
  uncertainty of the difference exceeds half the band width. The prediction
  counts only the capacitive energy; a measured difference above the band
  with the waveforms of E1 and E2 confirmed would point to loss the balance
  leaves out (channel overlap, reverse recovery), not to an error in the
  boundary.
- **Cost:** half a day; a two-port power analyser.

## Returning results

One CSV file, `measurements/measured.csv`, with the columns `id` (as in the
table above and in `results/hardware_predictions.csv`), `measured`,
`expanded_uncertainty` (same unit as the prediction, coverage factor 2), and
free columns `instrument`, `effective_dead_time_ns`, `temperature_C`, `date`,
`notes`. Waveform captures as CSV or the oscilloscope's binary format next to
it, named by id.

The comparison is rerun with

    python src/compare_measurement.py measurements/measured.csv

which prints and writes `results/measurement_comparison.csv` with the verdict
per row. If the measured effective dead time, inductances or node capacitance
differ from the reference values, set them in `POINTS` and `FACTORS` of
`src/hardware_predictions.py`, rerun `python src/hardware_predictions.py`, and
state the change as a dated deviation; the predictions are then for the
hardware as measured, and the bands shrink to the measurement uncertainty of
those parameters.
