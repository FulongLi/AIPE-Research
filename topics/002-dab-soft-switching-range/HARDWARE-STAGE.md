# Hardware stage (to be validated): 002 Soft-switching range of the 10 kW dual active bridge

Nothing in this topic has been built or measured by AIPE. This file hands the
open part over. One row per prediction; rows are ordered so that the cheapest
decisive experiment comes first: drain waveforms at 400 V and two powers, the
same with a shorter dead time, the voltage extremes, the loss difference, and
last the charge measurement that narrows the device model.

Common to all rows unless a row says otherwise. Reference design as in
`claims.md`: 800 V port 1, turns ratio 2, 35 µH, 5.18 mH, 100 kHz, single phase
shift, C4MS047120K on the 800 V bridge and C3M0025065K on the 400 V bridge,
power flow from port 1 to port 2, heat sink at room temperature. Predicted
values and bands are in `results/hardware_predictions.csv` (the id in brackets
is the id in that file) and, for H10, in `results/coss_fit.json`. The band is
the envelope of the model over output charge ±20 %, dead time ±20 ns, series
inductance ±5 %, 100 pF stray capacitance per switching node and the
capacitance forms. "Dead time" is the interval in which both devices of a leg
are off, measured at the device gates, not the value written into the
controller.

- **build (all rows but H10):** a dual active bridge with the reference
  design's parameters and devices. No AIPE board exists: the power boards of
  the reference design are unfinished (AIPE-Workflows v0.5.1,
  `examples/dab-10kw`, commit `e0d11fb`, board gate fail). Any 800 V to 400 V
  bridge with these two devices, 35 µH ± 5 % and a turns ratio of 2 serves, if
  its series inductance, magnetising inductance and the capacitance at the
  switching nodes are measured and reported. Open-loop single phase shift set
  by port power; port 2 held by a source-sink or an electronic load in
  constant-voltage mode.
- **measurement (H1 to H7):** drain-source and gate-source voltage of a
  low-side device of the bridge named (ground-referenced on that bridge), read
  at the instant the gate voltage leaves its off level.
- **instrument (H1 to H7):** class: oscilloscope with a 100:1 high-voltage
  passive probe on the drain and a low-capacitance passive probe on the gate.
  Requirement: 200 MHz or more and 1 GS/s or more, the two channels deskewed
  to 1 ns, drain probe attenuation checked at DC against the bus voltmeter.
  Why that is enough: the model's rising edge takes some 20 ns at 6.9 kW and
  the fall-back moves the drain by up to about 15 V/ns
  (`results/waveform_examples.json`), so 5 % of the bus voltage (40 V)
  corresponds to about 3 ns; a 2 % attenuation error is 16 V. A high-side
  device needs an optically isolated probe (60 dB common-mode rejection or
  better at 50 MHz); a conventional high-voltage differential probe does not
  resolve a 15 V gate signal on an edge of this speed.
- **criterion (all rows):** confirmed if the measured value lies inside the
  band widened by the expanded measurement uncertainty; refuted if it lies
  outside; inconclusive if the measurement uncertainty exceeds half the band
  width or, for voltages, 5 % of the bus voltage, whichever is larger.

## Rows

### H1 (W1-a)

- **prediction:** at 400 V and 2 kW the 800 V bridge turns on hard, where the
  current-direction rule says soft.
- **quantity:** drain-source voltage of an incoming 800 V-bridge device at its
  gate turn-on.
- **operating_point:** 800 V, 400 V, 2.0 kW, 100 kHz, dead time 200 ns, single
  phase shift.
- **predicted:** value 757, low 504, high 800, unit V, dominated_by stray
  capacitance at the switching node.
- **build, measurement, instrument:** as above.
- **criterion:** confirmed between 504 V and 800 V; refuted below 504 V, in
  particular if the device turns on at zero voltage; inconclusive as above.

### H2 (W2-a)

- **prediction:** at 400 V and 7.5 kW the 800 V bridge turns on soft.
- **quantity:** as H1.
- **operating_point:** 800 V, 400 V, 7.5 kW, 100 kHz, 200 ns.
- **predicted:** value 0, low 0, high 40, unit V, dominated_by the
  soft-switching threshold of 5 % of the bus voltage (the model's own band is
  0 V to 0 V).
- **build, measurement, instrument:** as above.
- **criterion:** confirmed at or below 40 V; refuted above; inconclusive as
  above.

### H3 (W5-a)

- **prediction:** with a 100 ns dead time the 800 V bridge is soft again at
  400 V and 3 kW, where it is hard with 200 ns (`efficiency.csv`: 635 V).
- **quantity:** as H1.
- **operating_point:** 800 V, 400 V, 3.0 kW, 100 kHz, dead time 100 ns.
- **predicted:** value 0, low 0, high 40, unit V, dominated_by the
  soft-switching threshold (model band 0 V to 1 V).
- **build:** as above with the effective dead time set to 100 ns ± 10 ns;
  check at rated power first that this leaves no shoot-through with the gate
  driver in use.
- **measurement, instrument:** as above.
- **criterion:** confirmed at or below 40 V; refuted above; inconclusive as
  above.

### H4 (W6-b)

- **prediction:** at 350 V and 5 kW the 400 V bridge turns on hard, where the
  current-direction rule says soft above 4.5 kW.
- **quantity:** drain-source voltage of an incoming 400 V-bridge device at its
  gate turn-on.
- **operating_point:** 800 V, 350 V, 5.0 kW, 100 kHz, 200 ns.
- **predicted:** value 337, low 318, high 347, unit V, dominated_by series
  inductance.
- **build, measurement, instrument:** as above, probes on the 400 V bridge
  (5 % of bus is 17.5 V there).
- **criterion:** confirmed between 318 V and 347 V; refuted outside;
  inconclusive as above.

### H5 (W8-a)

- **prediction:** at 450 V and 7.5 kW the 800 V bridge turns on hard, where
  the current-direction rule says soft above 5.4 kW.
- **quantity:** as H1.
- **operating_point:** 800 V, 450 V, 7.5 kW, 100 kHz, 200 ns.
- **predicted:** value 784, low 530, high 800, unit V, dominated_by stray
  capacitance.
- **build, measurement, instrument:** as above.
- **criterion:** confirmed between 530 V and 800 V; refuted below;
  inconclusive as above.

### H6 (W3-a) and H7 (W9-a): where the boundary lies

- **prediction:** partial voltage at turn-on on the steep part of the
  boundary. These two rows have wide bands and decide little; they locate the
  boundary once H1 to H5 have decided whether the model is right at all.
- **quantity:** as H1.
- **operating_point:** H6: 800 V, 400 V, 4.0 kW, 200 ns. H7: 800 V, 450 V,
  10 kW, 200 ns.
- **predicted:** H6: value 288, low 90, high 611, unit V, dominated_by dead
  time. H7: value 86, low 19, high 283, unit V, dominated_by dead time.
- **build, measurement, instrument:** as above.
- **criterion:** as in the common definition.

### H8 (D1) and H9 (D2): loss difference between two dead times

- **prediction:** shortening the dead time from 200 ns to 100 ns at the same
  operating point lowers the converter loss by the capacitive turn-on energy.
- **quantity:** converter loss at 200 ns minus converter loss at 100 ns.
- **operating_point:** H8: 800 V, 400 V, 2.0 kW. H9: 800 V, 400 V, 3.0 kW.
  Heat-sink temperature held equal between the two settings.
- **predicted:** H8: value 26.6, low 11.5, high 34.1, unit W, dominated_by
  stray capacitance. H9: value 15.7, low 4.5, high 33.6, unit W, dominated_by
  dead time.
- **build:** as above, dead time switchable between 200 ns and 100 ns.
- **measurement:** DC port powers on both ports, the two dead times alternated
  after thermal settling, difference of the losses.
- **instrument:** class: two-port power analyser. Requirement: 0.05 % of
  reading plus 0.05 % of range or better. Why that is enough: at 2 kW that is
  about 3 W of loss uncertainty before the differential method cancels gain
  and offset, against a predicted 26.6 W. Electrical measurement suffices for
  these two rows. It does not at 4 kW and above, where the predicted turn-on
  loss is 4 W (0.7 W to 14 W) on a loss of about 49 W
  (`results/efficiency.csv`); that would need calorimetry and decides nothing
  the waveforms have not decided, so no such row is requested.
- **criterion:** as in the common definition. A difference above the band
  with H1 and H3 confirmed points to loss the balance leaves out (channel
  overlap, reverse recovery), not to an error in the boundary.

### H10: output charge against voltage of the two parts

- **prediction:** the charge of the 400 V-bridge device away from 400 V
  follows the fitted law. This row does not test the boundary; it is the
  cheapest experiment that narrows the device model, which rests on four
  datasheet scalars per part and on an assumed ±20 % part tolerance. In the
  model the capacitance form moves the 400 V boundary by at most 0.13 kW and
  the ±20 % charge by about 0.23 kW (`results/sensitivities.csv`).
- **quantity:** output charge Q_oss of C3M0025065K from 0 V to 350 V and to
  450 V (and of C4MS047120K to 700 V and 800 V), gate shorted to source, 25 °C.
- **operating_point:** single device, off state, 25 °C; five parts of each
  type.
- **predicted:** C3M0025065K to 350 V: value 126.5, low 101, high 152, unit
  nC; to 450 V: value 145.3, low 116, high 174, unit nC; dominated_by the
  assumed ±20 % part tolerance (the three capacitance forms differ by less
  than 1 %).
- **build:** no converter; the two device types, a fixture.
- **measurement:** capacitance against drain-source voltage with a DC bias
  integrated to charge, or the charge taken directly from a slow constant-
  current charging ramp.
- **instrument:** class: power device analyser or impedance analyser with a
  high-voltage bias fixture. Requirement: bias to 800 V, capacitance
  uncertainty of 3 % or better from 20 pF to 3 nF. Why that is enough: the
  band to resolve is ±20 %.
- **criterion:** as in the common definition. Whatever the verdict, the
  measured curve replaces the fitted law and the predictions H1 to H9 are
  rerun with it.

## Test matrix and practicalities

- Points: 400 V at 2.0, 4.0, 7.5 kW with 200 ns (H1, H6, H2); 400 V at 3.0 kW
  with 100 ns (H3); 350 V at 5.0 kW (H4); 450 V at 7.5 and 10 kW (H5, H7);
  loss pairs at 400 V, 2.0 and 3.0 kW (H8, H9). Three captures per waveform
  point; three alternations per loss pair.
- Temperatures: room temperature; H1 once more at operating temperature.
- Nuisance variables to control and record: the effective dead time at the
  gates at every point (if it is not within ±20 ns of the nominal value,
  adjust the controller or report it); probe deskew on a common edge; bus
  voltages; the measured series and magnetising inductance and node
  capacitance of the hardware; heat-sink temperature for H8 and H9.
- Cost and time: an existing bridge, one oscilloscope and two probes, one day
  for H1 to H7; a power analyser and half a day for H8 and H9; a device
  analyser and half a day for H10.
- Safety: 800 V DC and 10 kW. Enclosure, discharge of the DC links before
  probing, probes rated for the bus voltage with their derating over
  frequency observed.

## Returning results

One CSV file, `measurements/measured.csv`, with the columns `id` (the id in
brackets above, as in `results/hardware_predictions.csv`), `measured`,
`expanded_uncertainty` (same unit as the prediction, coverage factor 2), and
free columns `instrument`, `effective_dead_time_ns`, `temperature_C`, `date`,
`notes`. Waveform captures and the measured charge curves as CSV next to it,
named by id.

The comparison is rerun with

    python src/compare_measurement.py measurements/measured.csv

which writes `results/measurement_comparison.csv` with the verdict per row. If
the measured effective dead time, inductances or node capacitance differ from
the reference values, set them in `src/hardware_predictions.py`, rerun it, and
record the change as a dated deviation; the bands then shrink to the
measurement uncertainty of those parameters.
