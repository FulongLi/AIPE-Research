# Hardware stage (to be validated): 001 Core loss under dual-active-bridge flux waveforms

Nothing in this topic has been built or measured by AIPE. This file hands the
open part over. One row per prediction; rows are ordered so that the cheapest
decisive experiment comes first. The fields are the ones the AIPE website's
research page takes.

The predicted values are the measured N87 toroid table (Princeton MagNet) read
at the operating point of the published transformer and scaled by the
effective volume of E 70/33/32 (102 cm^3). The bands are
**assumptions** about the transfer from that toroid to the wound E core
(20 % for an absolute loss, 10 %, 6 % and 5 % for
the three ratios); the table itself scatters by at most 1.3 % rms about
the reading. The experiments test exactly that transfer. Values:
`results/hardware_predictions.csv`.

Why a no-load test is enough: in this design the series inductance is outside
the transformer, so the core flux is the integral of one bridge voltage, a
50 % triangle whose amplitude does not depend on load or phase shift
(analysis). The loaded converter adds nothing to the core excitation except a
possible DC bias.

## Rows

### H1

- **id:** `H1`
- **prediction:** At no load and with the core at 25 degC the core loss of the wound E 70/33/32 is 33.9 W, as the toroid table says, and not the 46.6 W of the shipped iGSE.
- **quantity:** core loss
- **operating_point:** 100 kHz, 0.146 T, 50 % triangle, zero bias, core at 25 degC
- **predicted:** value 33.9, low 27.1, high 40.7, unit W; dominated_by: transfer from the toroid specimen of the table to the E core (shape, lot); assumed, not derived.
  For comparison the shipped iGSE gives 46.6 (outside the band).
- **build:** the published transformer, AIPE-Workflows tag `v0.5.1` (commit `e0d11fb5dc48f56d6843c7e042d74b1f6ca423d8`, `examples/dab-10kw/results-linux/tasks/magnetics-transformer-design/magnetics-design-result.json`): core set E 70/33/32 in N87, ungapped, 20 primary and 10 secondary turns; thin wire is enough, the secondary stays open. One full bridge on the primary at 800 V DC, 100 kHz, 50 % duty (or 400 V on the 10-turn winding), series blocking capacitor.
- **measurement:** two-winding B-H loop: voltage of the open winding times current of the driven winding, averaged over the cycle, with the transformer at no load
- **instrument:** class: oscilloscope of at least 200 MHz with a high-voltage differential probe and a coaxial shunt or current probe of at least 50 MHz each, deskewed; requirement: 5 % of the loss. The magnetising branch draws about 236 VA (peak magnetising current 0.51 A, tool estimate of 3.9 mH), power factor about 0.14; a channel skew of 2 ns shifts the result by about 0.3 W (0.9 %). The effect to resolve, table against model, is +37 %: an electrical measurement is enough, calorimetry is not needed.
- **criterion:** confirmed if the measured value lies in 27.1 to 40.7; refuted if outside;
  inconclusive if the measurement uncertainty is wider than the band (half-width 6.8).

### H2

- **id:** `H2`
- **prediction:** The core loss at 25 degC is 1.87 times the core loss at 90 degC (shipped iGSE: 2.66).
- **quantity:** ratio of core loss at 25 degC to core loss at 90 degC
- **operating_point:** 100 kHz, 0.146 T, 50 % triangle, zero bias
- **predicted:** value 1.87, low 1.68, high 2.05, unit 1 (ratio); dominated_by: temperature non-uniformity of a large core and lot variation of the temperature of minimum loss; assumed.
  For comparison the shipped iGSE gives 2.66 (outside the band).
- **build:** As H1, in a thermal chamber or oil bath.
- **measurement:** two-winding B-H loop: voltage of the open winding times current of the driven winding, averaged over the cycle, with the transformer at no load, ratio of the two temperatures
- **instrument:** class: oscilloscope of at least 200 MHz with a high-voltage differential probe and a coaxial shunt or current probe of at least 50 MHz each, deskewed; requirement: 3 % of the ratio; probe gain errors cancel. At 90 degC the power factor is about 0.08, so 2 % needs a skew below 2.4 ns; verify the deskew on a non-inductive load. The two candidate values differ by +42 %.
- **criterion:** confirmed if the measured value lies in 1.68 to 2.05; refuted if outside;
  inconclusive if the measurement uncertainty is wider than the band (half-width 0.19).

### H3

- **id:** `H3`
- **prediction:** At no load and with the core at 90 degC the core loss is 18.2 W.
- **quantity:** core loss
- **operating_point:** 100 kHz, 0.146 T, 50 % triangle, zero bias, core at 90 degC
- **predicted:** value 18.2, low 14.5, high 21.8, unit W; dominated_by: transfer from the toroid specimen of the table to the E core (shape, lot); assumed, not derived.
  For comparison the shipped iGSE gives 17.6 (inside the band).
- **build:** As H2.
- **measurement:** calorimetry of the transformer at no load (or the two-winding B-H loop if the skew requirement of H2 is shown to be met)
- **instrument:** class: closed calorimeter or steady-state substitution with DC heating, resolving 1 W; requirement: 5 % of 18 W. This row tests the transfer from the toroid to the E core only: the table (18.2 W) and the shipped iGSE (17.6 W) both lie inside the band and cannot be told apart by it.
- **criterion:** confirmed if the measured value lies in 14.5 to 21.8; refuted if outside;
  inconclusive if the measurement uncertainty is wider than the band (half-width 3.6).

### H4

- **id:** `H4`
- **prediction:** A DC field of 15 A/m in the ferrite raises the core loss at 25 degC by 20 %; the model has no such term.
- **quantity:** ratio of core loss with 15 A/m DC field in the ferrite to core loss without
- **operating_point:** 100 kHz, 0.146 T, 50 % triangle, core at 25 degC
- **predicted:** value 1.20, low 1.13, high 1.27, unit 1 (ratio); dominated_by: knowledge of the DC field inside the ferrite of a mated E core (residual gap); assumed.
  For comparison the shipped iGSE gives 1.00 (outside the band).
- **build:** As H1, with a DC current source feeding a third winding through a choke. 15 A/m is 2.2 ampere-turns for an ideal ungapped core (0.11 A in 20 turns); with a residual mating gap more, by the ratio of material to effective permeability (tool estimate 2200 / 1698). Measure the small-signal inductance of the mated set first and scale the DC ampere-turns by it.
- **measurement:** two-winding B-H loop: voltage of the open winding times current of the driven winding, averaged over the cycle, with the transformer at no load, ratio with and without bias
- **instrument:** class: oscilloscope of at least 200 MHz with a high-voltage differential probe and a coaxial shunt or current probe of at least 50 MHz each, deskewed; DC current source with 1 % accuracy; requirement: 3 % of the ratio against a predicted rise of 20 %. Interpolated from the table under a quadratic rise, the loss is 10 % up at about 1.6 ampere-turns at 25 degC and 2.0 at 90 degC (ungapped).
- **criterion:** confirmed if the measured value lies in 1.13 to 1.27; refuted if outside;
  inconclusive if the measurement uncertainty is wider than the band (half-width 0.07).

### H5

- **id:** `H5`
- **prediction:** With a flat dwell of 0.2 of the period the core loss at 90 degC is 1.34 times that of the triangle of equal amplitude (shipped iGSE: 1.24). Relevant only if the leakage is integrated into the transformer.
- **quantity:** ratio of core loss with flat dwell fraction 0.2 to core loss of the triangle of equal amplitude
- **operating_point:** 100 kHz, 0.146 T, zero bias, core at 90 degC
- **predicted:** value 1.34, low 1.28, high 1.41, unit 1 (ratio); dominated_by: lot variation of the relaxation behaviour; assumed.
  For comparison the shipped iGSE gives 1.24 (outside the band).
- **build:** As H2, driven by a full bridge with phase-shifted legs (voltage +V, 0, -V, 0) and the DC link raised by 1 / 0.8 to keep the amplitude.
- **measurement:** calorimetry at no load, ratio of the two waveforms at equal amplitude and temperature
- **instrument:** class: closed calorimeter or steady-state substitution with DC heating, resolving 0.5 W; requirement: 3 % of the ratio; the two candidate values differ by -8 %, the smallest effect of the five, and the stepped voltage makes the electrical method more exposed to skew.
- **criterion:** confirmed if the measured value lies in 1.28 to 1.41; refuted if outside;
  inconclusive if the measurement uncertainty is wider than the band (half-width 0.07).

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
