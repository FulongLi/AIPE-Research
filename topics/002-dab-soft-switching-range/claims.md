# Claims: 002 Soft-switching range of the 10 kW dual active bridge

Configuration of every claim unless it says otherwise: 800 V port 1, turns
ratio 2, 35 µH series inductance on the primary side, 5.18 mH magnetising
inductance on the transformer side, 100 kHz, single phase shift, dead time
200 ns centred on the ideal instant, C4MS047120K on the 800 V bridge and
C3M0025065K on the 400 V bridge, power flow from port 1 to port 2. "Soft" means
a drain-source voltage of at most 5 % of the bus voltage at gate turn-on.
"Boundary power" is the lowest power above which a bridge stays soft up to
10 kW. A is the current-direction rule as `aipe-electrical` v0.6.0 computes it,
B1 and B2 the two energy forms, C the time-domain solution of this topic (see
`PREREGISTRATION.md`).

Result files are in `results/`; all are produced by `python src/run_all.py` at
commit `291af71`. The model (`src/model.py`) was frozen at commit `98db117`,
before the checker's circuit results were seen, and has not changed since.

| Id | Claim | Evidence type | Tolerance | Result file | Commit | Checked by the checker |
| --- | --- | --- | --- | --- | --- | --- |
| C1 | At 400 V the model predicts that the 800 V (leading) bridge is soft only above 5.2 kW. Rule A sees no boundary (soft down to 100 W), B1 gives 1.9 kW, B2 2.5 kW. | analysis | band 3.3 to 6.5 kW (dead time ±20 ns dominates; charge ±20 %, inductance ±5 %, 100 pF stray, capacitance form) | `boundaries.csv`, `uncertainty.json` | `291af71` | agree: circuit 5.15 kW (-72 W); B1, B2 by closed form within 9 W; band not rechecked |
| C2 | At 400 V the model predicts that the 400 V (lagging) bridge is soft above 0.83 kW (rule A: no boundary). | analysis | band 0.5 to 1.7 kW (stray capacitance dominates) | `boundaries.csv`, `uncertainty.json` | `291af71` | agree: circuit 0.82 kW |
| C3 | At 350 V the model predicts that the 400 V bridge is soft only above 5.9 kW (rule A: 4.5 kW). At 450 V the 800 V bridge is not soft anywhere up to 10 kW (rule A: soft above 5.4 kW; B2: above 7.7 kW). | analysis | 350 V: band 5.5 to 6.4 kW. 450 V: the lowest corner of the band is soft above 8.5 kW | `boundaries.csv`, `uncertainty.json` | `291af71` | agree: circuit 5.79 kW at 350 V; at 450 V it crosses the 5 % line at 10.3 kW (91 V at 10 kW against 86 V) |
| C4 | The share of the plane (100 W to 10 kW, 350 V to 450 V) in which all eight switches are soft is 74 % under A, 58 % under B1, 61 % under B2 and 38 % under C. By the pre-registered threshold (at least 10 percentage points, or 1 kW at 400 V, beyond the band) the current-direction rule is misleading for this design: confirmed. | analysis | C: band 30 to 48 % on the sensitivity grid (37 % nominal on that grid) | `plane_fraction.json`, `uncertainty.json` | `291af71` | agree: A, B1, B2 identical on the same grid (a fine quadrature gives 75.5, 59.4, 61.9 %); C 38 to 39 % from circuit boundaries at five voltages; band not rechecked |
| C5 | What sets the boundary of the leading bridge is the dead time, not the capacitor charge alone: after the transition completes the series current reverses inside the dead time (slope (V1 + n·V2)/L, 45.7 A/µs at 400 V) and the bridge voltage falls back before the gate turns on. With 100 ns the boundary at 400 V is 2.2 kW and the soft share 54 %; with 300 ns 8.5 kW and 20 %; 75 ns to 125 ns are within 0.25 kW of the best. | analysis | sensitivity grid: 10 V and 0.5° steps; boundary values resolve to about 0.1 kW | `sensitivities.csv`, `waveform_examples.json` | `291af71` | agree: circuit 2.18 kW at 100 ns, 3.01 kW at 150 ns (model 3.20 kW, the largest difference found), 8.49 kW at 300 ns; mechanism confirmed with the qualifications below; soft shares at other dead times not checked |
| C6 | No setting explored keeps all eight switches soft over the plane. The largest soft share found is 60 % (dead time 100 ns with a 1 mH magnetising inductance on the bridge-1 side); 50 µH gives 57 %, a turns ratio of 1.8 to 2.2 between 19 % and 44 %. Under single phase shift the boundary at the voltage extremes stays near or above half load. | analysis | as C5 | `sensitivities.csv` | `291af71` | not checked beyond the dead-time cases |
| C7 | The charge and energy balance gives, at 400 V, an added turn-on loss of 19.7 W at 1 kW, 27.2 W at 2 kW and 15.7 W at 3 kW where rule A and the device loss evaluation assume none; with the tool chain's other losses this lowers the estimated efficiency by 1.8, 1.3 and 0.5 percentage points. By the pre-registered threshold (0.5 point at 1 kW or more where A reports soft switching) the consequence is material. Fully hard switching costs 34.8 W on the 800 V bridge and 17.7 W on the 400 V bridge at 350 V. | analysis (loss from the balance); the efficiency is an estimate | loss band at 2 kW 13 to 35 W, at 3 kW 5 to 34 W (`hardware_predictions.csv`); efficiency excludes the series inductor, for which no design exists | `efficiency.csv`, `hardware_predictions.csv` | `291af71` | agree on the formula and on 19.6 W, 25.2 W, 15.5 W with the checker's law (the 2 kW value moves by about ±1.5 W with the capacitance shape); circuit P1 - P2 consistent at one point; efficiency chain not checked |
| C8 | A switched circuit written independently by the checker (ngspice 42, its own capacitance law, on-resistance and diode) gives the same drain voltage at turn-on on the pre-registered grid of 36 points: within 10 % of the bus voltage at 100 % of the points for the 800 V bridge and 97 % for the 400 V bridge (largest differences 2.0 % and 11.6 %), port power within 0.7 % of rated, grid-interpolated boundaries within 84 W. Pre-registered verdict: confirmed. | circuit simulation | circuit time step 1 ns against 0.5 ns: at most 0.07 % of bus; model integrator tolerance: below 1e-8 of bus | `confirmation.json`, `confirmation.csv`, `review/results/sim_grid.csv`, `review/results/sim_timestep.csv`, `convergence.json` | `291af71` | the checker produced the circuit data and recounted: 36 of 36 and 35 of 36 points, 72 of 72 soft-or-hard verdicts equal. Its caution: three of the six grid-interpolated boundaries in `confirmation.json` are not real boundaries on so coarse a grid; its fine scans (differences 5 W to 192 W) carry the boundary criterion |
| C9 | The Level 2 circuit of `aipe-electrical` v0.6.0 (linear 187 pF, written by that tool) shows the same fall-back: 275 V, 142 V and 803 V on the incoming 800 V device just before conduction at commanded 8°, 10° and 5°, against 282 V, 129 V and 764 V from the model with the same linear capacitance (within 5 % of bus). That tool's summary value `v_ds_before_turn_on` reads about 1 V at the same points, because it samples at the 7.5 V gate crossing, after the channel has begun to conduct. | circuit simulation | 5 % of bus; step halving changes the reading by 0.14 % of bus | `anchors.json` | `291af71` | agree at 8° (276 V in the waveform, 1.27 V in the summary); 5° and 10° not checked |
| C10 | The publisher of a 10 kW design of the same kind states that at 800 V, 450 V and 6.5 A its port-2 bridge hard-switches under single phase shift. The model, given that design's stated parameters, says the same in all nine variants tried (magnetising inductance absent or on either side, charge scaled 0.5 to 2); rule A with the magnetising current counted says soft in three of them. This is consistency with a publisher's statement, not a comparison with a measurement of AIPE. | comparison with a published statement (AIPE-Workflows fact sheet of the design guide) | qualitative (hard or soft) | `external_anchor.json` | `291af71` | fact sheet read and says what it is cited for; one circuit run gives 437 V of 450 V |
| C11 | Sanity anchors: the model with zero capacitance and zero dead time returns the analytical model's 10 kW, 14.2857 A and 22 857 W within 7e-9; it reproduces the closed-form resonant transition within 1e-11 of the bus voltage and the minimum current within 3e-6. | analysis | 1e-6, 1e-4, 1e-3 (pre-registered) | `anchors.json` | `291af71` | the checker ran its own versions |

Evidence types: analysis; circuit simulation; field simulation; comparison with
open measurements (name the source). No claim here rests on a measurement.

Hypotheses of the pre-registration: H1 supported (C1, C4). H2 not supported as
stated: at 350 V the lagging bridge's boundary is 1.4 kW above rule A, because
the transition it drives itself still takes time and the power sticks at the
level where it completes (C3). H3 supported within the explored range (C6).

## Validity envelope

800 V port 1 (700 V as one sensitivity), 350 V to 450 V port 2, 100 kHz, 100 W
to 10 kW, port 1 to port 2 (the reverse direction is reported only as
boundaries in `plane_fraction.json`; with the roles of the bridges exchanged, though
not as an exact mirror image), single phase shift, steady state, stiff ports, 25 °C
capacitance values.

Included: voltage-dependent output capacitance, dead time, series and
magnetising inductance, ideal body-diode clamping. Left out, in the model and
in both circuits alike: channel turn-off dynamics and gate-drain capacitance
apart from C_oss, common-source and loop inductance, gate-drive delay spread
and drift, transformer and layout capacitance (only a lumped linear stand-in as
a sensitivity), reverse recovery, temperature, DC-link ripple, the leakage
split. The capacitance shape is a law fitted to four scalars per device, not a
measured curve; the port-2 charge away from 400 V is therefore model, not data.

## Qualifications from the checker

- C5 describes the upper part of the hard region at 400 V (about 8° to 13°
  commanded). Below about 7° the swing of the 800 V bridge does not complete at
  all, and with a 100 ns dead time the boundary is set by the swing time
  itself, not by the reversal. A rule of thumb "switching current at least
  slope times (dead time minus swing time)" is conservative by about one
  degree of phase shift.
- The circuit's boundary lies below the model's in all eleven comparisons
  (5 W to 192 W); its 2 ns gate ramps leave 198 ns instead of 200 ns, which
  would explain part of it and was not tested.
- The map is drawn against power, but power against commanded phase shift has
  flat and steep ranges once a bridge is hard-switched, and at 375 V and below
  small forward powers need a negative commanded phase shift. A controller
  that commands the phase shift meets these as dead bands and jumps.
- The 5 % line is a choice: 10 % would put the 400 V boundary about 0.3 kW
  lower, 2 % about 0.4 kW higher (checker's circuit).
- The checker could not verify the freeze of the model from the working tree;
  the history shows it: `git log -- src/model.py` has one commit, `98db117`.

## The device data and how much rests on the capacitance law

The four scalars per device were checked against each other before fitting
(`results/coss_fit.json`, `scalar_consistency`): the two stored energies imply
a mean capacitance of 58.0 pF between 800 V and 1000 V for the 1200 V part,
against the printed 57 pF at 1000 V, and 181 pF between 400 V and 600 V for the
650 V part, against 178 pF at 600 V; the time-related capacitance exceeds the
energy-related one by factors of 1.64 and 1.44, as a capacitance falling with
voltage requires. No disagreement beyond rounding was found. One inconsistency
lies outside the database: the device shortlist of the reference design labels
the 37 µJ of the 1200 V part as "0 to 800 V", while the database record gives
it at 1000 V; only the latter is consistent with the other three scalars.

The three fitted forms differ by less than 1 % in charge at 350 V and 450 V on
the 400 V bridge. In the band of the 400 V boundary of the leading bridge
(3.3 kW to 6.5 kW) the capacitance form accounts for at most 0.13 kW and the
assumed ±20 % of charge for about 0.23 kW; the dead time (±0.7 kW for ±20 ns)
dominates (`results/sensitivities.csv`). The checker's different law moved its
turn-on voltages by at most 11 V when its free shape parameter was varied.

## What would change the conclusion

- An effective dead time different from 200 ns. Gate-driver propagation and
  the device's own turn-off delay shorten or lengthen the interval in which the
  bridge is free; ±20 ns moves the 400 V boundary by about ∓0.7 kW. A measured
  effective dead time near 100 ns would move the design to the favourable end
  of the range without any change of hardware.
- Capacitance at the switching nodes well above 100 pF (transformer, heat
  sink): it slows the fall-back and lowers the leading bridge's boundary while
  raising the lagging bridge's.
- A controller that adapts the dead time to the current, or a modulation with
  more than one degree of freedom: both are outside this topic.
- Device capacitance far from the datasheet typical values, or a strong
  temperature dependence: ±20 % charge moves the 400 V boundary by about
  ∓0.2 kW only, so this is the weaker lever.
- For the loss claims: turn-on loss beyond the capacitive balance (channel and
  current overlap, reverse recovery where the diode still conducts) would make
  the consequence larger, not smaller.

## What a human has and has not reviewed

No person has reviewed the code, the numbers, the figures or this text. The
device scalars are machine-transcribed in the database and not reviewed by a
person there either. The checker is an automated agent in a separate context
(`review/report.md`). Nothing has been built or measured.
