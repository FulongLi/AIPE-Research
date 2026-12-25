# Hardware stage (to be validated): 001 Core loss under dual-active-bridge flux waveforms

Nothing in this topic has been built or measured by AIPE. This file hands the
open part over. Rows are ordered so that the cheapest decisive experiment comes
first.

The predictions are the measured N87 toroid table (Princeton MagNet) read at
the operating point of the published transformer and scaled by the effective
volume of E 70/33/32 (102 cm^3). The bands are
**assumptions** for the transfer from that toroid to the wound E core; the
table itself scatters by at most 1.3 % rms about the reading. The
experiments exist to test exactly that transfer. Values:
`results/hardware_predictions.csv` (commit feeef5d for its inputs).

## Predictions to test

| Id | Quantity | Operating point | Predicted value | Band | What dominates the band | Shipped iGSE for comparison |
| --- | --- | --- | --- | --- | --- | --- |
| P1 | core loss | 100 kHz, 0.146 T, 50 % triangle, zero bias, core at 25 degC | 33.9 W | 27.1 to 40.7 W | transfer from the toroid specimen of the table to the E core (shape, lot); assumed, not derived | 46.6 W (outside the band) |
| P2 | ratio of core loss at 25 degC to core loss at 90 degC | 100 kHz, 0.146 T, 50 % triangle, zero bias | 1.87 | 1.68 to 2.05 | temperature non-uniformity of a large core and lot variation of the temperature of minimum loss; assumed | 2.66 (outside the band) |
| P3 | core loss | 100 kHz, 0.146 T, 50 % triangle, zero bias, core at 90 degC | 18.2 W | 14.5 to 21.8 W | transfer from the toroid specimen of the table to the E core (shape, lot); assumed, not derived | 17.6 W (inside the band) |
| P4 | ratio of core loss with 15 A/m DC field in the ferrite to core loss without | 100 kHz, 0.146 T, 50 % triangle, core at 25 degC | 1.20 | 1.13 to 1.27 | knowledge of the DC field inside the ferrite of a mated E core (residual gap); assumed | 1.00 (outside the band) |
| P5 | ratio of core loss with flat dwell fraction 0.2 to core loss of the triangle of equal amplitude | 100 kHz, 0.146 T, zero bias, core at 90 degC | 1.34 | 1.28 to 1.41 | lot variation of the relaxation behaviour; assumed | 1.24 (outside the band) |

Device for all rows: the published transformer, AIPE-Workflows tag `v0.5.1`
(commit `e0d11fb5dc48f56d6843c7e042d74b1f6ca423d8`),
`examples/dab-10kw/results-linux/tasks/magnetics-transformer-design/magnetics-design-result.json`:
core set E 70/33/32 in N87, ungapped, 20 primary turns, 10 secondary turns.
For P1 to P4 the windings may be thin wire: the secondary is left open and
carries no current.

Why the no-load test is enough for P1 to P4: in this design the series
inductance is outside the transformer, so the core flux is the integral of one
bridge voltage, a 50 % triangle whose amplitude does not depend on load or
phase shift (analysis; pre-registration, "Which rows correspond"). The
loaded converter adds nothing to the core excitation except DC bias.

## Experiments

### E1: no-load core loss at room temperature (tests P1; cheapest, decisive between table and model)

- **Tests:** P1.
- **Device under test:** the wound core as above. Excitation: one full bridge
  on the primary at 800 V DC, 100 kHz, 50 % duty, secondary open (or 400 V on
  the 10-turn winding, primary open: same flux). Series blocking capacitor to
  force zero DC bias.
- **Measurement:** two-winding (B-H loop) method: voltage of the open winding,
  current of the driven winding, loss as the cycle average of their product.
  A two-winding electrical measurement is sufficient here and calorimetry is
  not needed, because the effect to resolve is large: the table predicts
  33.9 W, the shipped iGSE 46.6 W
  (+37 %). Instrument class: oscilloscope of at
  least 200 MHz with a high-voltage differential probe of at least 50 MHz and a
  coaxial shunt or current probe of at least 50 MHz, deskewed. Needed accuracy:
  5 % of the loss. The magnetising branch draws about 236 VA
  (peak magnetising current 0.51 A from the tool's estimate of
  3.9 mH), so the power factor is about 0.14 at 25 degC:
  a timing skew of 2 ns between the channels changes the result by about
  0.3 W (0.9 %), within the
  needed accuracy.
- **Test matrix:** core at 25 degC +- 3 K (thermocouple on the centre leg);
  bursts of at most 2 s so that the core does not warm by more than 3 K;
  5 repeats; also 700 V and 900 V equivalent amplitudes (0.128 and 0.165 T) to
  check the slope. Nuisance variables: probe deskew (verify on a non-inductive
  load), DC bias (check the mean current), mating of the core halves.
- **Acceptance criterion:** P1 confirmed if the measured loss lies in
  27.1 to 40.7 W; refuted if outside; inconclusive if the
  measurement uncertainty exceeds 20 % of the value. A result near
  46.6 W refutes the transfer of the table and supports the model.
- **Rough cost and time, safety:** one core set, one bobbin, an existing 800 V
  bridge; one day. 800 V DC link: enclosure, discharge, isolated probes.

### E2: the same at controlled core temperature (tests P2, P3)

- **Tests:** P2 (ratio), P3 (absolute value at 90 degC).
- **Device under test:** as E1, in a thermal chamber or oil bath.
- **Measurement:** as E1. The ratio P2 needs 3 %; it is the
  sharper test, since the table predicts 1.87 and the shipped iGSE
  2.66, and gain errors of the probes cancel. At 90 degC the
  power factor falls to about 0.08; holding 2 % then needs a skew below
  2.4 ns. If that cannot be shown, measure P3 calorimetrically
  (the loss is 18 W; a calorimeter resolving 1 W is enough). Note that P3
  cannot separate table from model: both lie inside the band
  (18.2 W and 17.6 W); it tests the transfer to the E core
  only.
- **Test matrix:** core at 25, 50, 70, 90 degC (soak until the centre leg is
  within 2 K), short bursts, 5 repeats each.
- **Acceptance criterion:** P2 confirmed inside 1.68 to 2.05;
  P3 confirmed inside 14.5 to 21.8 W; refuted outside;
  inconclusive if the measurement uncertainty exceeds the band.
- **Rough cost and time, safety:** thermal chamber; two days. As E1, plus hot
  surfaces.

### E3: DC bias (tests P4)

- **Tests:** P4.
- **Device under test:** as E1, with a DC current source feeding a third
  winding through a choke (or the blocking capacitor removed and a controlled
  duty offset).
- **Measurement:** as E1, ratio of loss with and without bias; needed accuracy
  3 % of the ratio, against a predicted rise of
  20 %. The prediction is stated for 15 A/m **inside the ferrite**.
  For an ideal ungapped core that is 2.2 ampere-turns
  (0.11 A in 20 turns); with a residual mating gap it is
  more by the ratio of material to effective permeability
  (tool estimate 2200 / 1698). Measure the small-signal
  inductance of the mated set first and scale the DC ampere-turns by it.
- **Test matrix:** 25 and 90 degC; DC ampere-turns for 0, 7.5 and 15 A/m in
  the ferrite; 5 repeats. Interpolated from the table under a quadratic rise,
  the loss is 10 % up at about 1.6 ampere-turns at 25 degC and 2.0 at
  90 degC (ungapped).
- **Acceptance criterion:** confirmed if the ratio at 25 degC lies in
  1.13 to 1.27; refuted outside; inconclusive if the
  uncertainty of the DC field in the ferrite, converted to the ratio, exceeds
  the band.
- **Rough cost and time, safety:** DC source and choke; one day after E2.

### E4: flat dwell (tests P5; only if a transformer with integrated leakage is considered)

- **Tests:** P5.
- **Device under test:** as E1, excited by a full bridge with phase-shifted
  legs (three-level voltage: +V, 0, -V, 0) so that the flux is a flat-topped
  trapezoid with a total dwell fraction of 0.2 at the same amplitude (the DC
  link is raised by 1 / 0.8).
- **Measurement:** as E2, ratio to the triangle at equal amplitude and
  temperature; needed accuracy 3 %; the table predicts
  1.34, the shipped iGSE 1.24. This is the smallest
  effect of the four and the one most exposed to skew, because the voltage
  has more edges; calorimetry is the safer method here.
- **Test matrix:** 90 and 25 degC, dwell fractions 0 and 0.2, 5 repeats.
- **Acceptance criterion:** confirmed inside 1.28 to 1.41;
  refuted outside; inconclusive if the uncertainty of the ratio exceeds
  5 %.
- **Rough cost and time, safety:** phase-shift modulation on the test bridge;
  two days.

## Not handed over

Total transformer loss and hot-spot rise in the loaded converter. They depend
on the design tool's copper-loss and thermal models, which this topic did not
examine; a row for them would have no band that this topic can justify.
Three-slope flux (uneven leakage split, voltage ratio away from 1): no
prediction, because the table does not cover it.

## Returning results

A CSV file with one line per measurement and the columns

`prediction_id, value, uncertainty, unit, core_temperature_degC, method, note`

where `value` is the loss in W for P1 and P3 and the ratio for P2, P4 and P5,
and `uncertainty` is the expanded measurement uncertainty in the same unit.
The comparison is rerun with

```
python src/compare_measured.py path/to/measured.csv
```

which reads `results/hardware_predictions.csv`, writes
`results/hardware_comparison.csv` and prints, per line, confirmed, refuted or
inconclusive by the criteria above.
