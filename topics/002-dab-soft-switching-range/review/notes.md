# Checker's notes: independent circuit simulation (topic 002)

Working notes of the checker, phase 1. Not the review report. Evidence type of
everything below: circuit simulation (ngspice 42), no measurement.

Independence: nothing under `src/`, `results/` or `figures/` of this topic was
read, imported or run. The `aipe_electrical` netlist generator was read for
its gate-timing convention and is not called. Inputs were read by the checker
from the reference design files (AIPE-Workflows v0.5.1, `examples/dab-10kw`)
and from the AIPE Semiconductor Database v3.6.0 through `aipe_devices`.

## Files

| File | Content |
| --- | --- |
| `sim/devices.py` | reads the device scalars, fits the checker's capacitance law |
| `sim/dabsim.py` | netlist generator, ngspice runner, raw-file reader, steady-state loop, measurements |
| `sim/run_grid.py` | one command: sanity checks, 36-point grid, time-step study; `--subset`, `--shape-ratio R` |
| `results/sim_grid.csv`, `sim_grid.json` | grid results (CSV: one row per point; JSON: metadata and every transition) |
| `results/sim_timestep.csv` | all 36 points at t_max 1 ns and 0.5 ns |
| `results/sim_sanity.json` | three sanity checks |
| `results/sim_grid_ratio4.*`, `sim_grid_ratio20.*`, `sim_sanity_ratio*.json` | capacitance-shape sensitivity, 14 points |
| `results/example_netlist.cir` | netlist of 400 V, 3 degrees (last steady-state stage) |
| `results/sim_solver_logs.txt` | ngspice log of the last stage of every point (memory lines and temp paths removed) |
| `results/device_scalars_checker.json` | the scalars used, with record ids (fallback when the database is absent) |

Reproduce from the topic directory, with ngspice on PATH and the virtualenv
active: `python review/sim/run_grid.py` (about 5 minutes on 4 cores), then
optionally `--shape-ratio 4` and `--shape-ratio 20` (1.5 minutes each).
Without ngspice it prints `skipped: ngspice not found` and exits 0. Tool
versions are recorded in `sim_grid.json` (ngspice 42, Python, numpy).

## Circuit

- Port 1: 800 V source. Port 2: DC source at V2. 100 kHz. Ideal transformer
  2:1 (VCVS and CCCS). 35 uH between bridge 1 and the transformer, 0.02 Ohm in
  series; 5.18 mH across the transformer primary winding (transformer side of
  the series inductance); 0.005 Ohm on the secondary side.
- Eight switches. Channel: conductance 1e-8 S + (1/R_on) * smoothstep(gate),
  R_on = database 25 degC typical R_DS(on) (47 mOhm at the 18 V gate row for
  the 800 V bridge, 25 mOhm for the 400 V bridge; record ids in the JSON). The
  reference Level 2 spec uses one 125 degC value of another part for all eight
  switches; that was not adopted.
- Body diode: smooth behavioural clamp, knee 0.8 V, 20 mOhm slope, no charge
  storage. This is an ideal-ish clamp and not a device value (a SiC body diode
  drops several volts; left out as in the pre-registration).
- Output capacitance: see next section. No gate-drain capacitance, no
  common-source or loop inductance, no reverse recovery, no winding
  capacitance, no temperature dependence.
- Gates: dead time 200 ns centred on the ideal instant. A gate edge is a 2 ns
  linear ramp centred on its nominal instant (outgoing: ideal - 100 ns,
  incoming: ideal + 100 ns), so the interval between end of turn-off ramp and
  start of turn-on ramp is 198 ns. Commanded phase shift delays the bridge-2
  pattern; positive = port 1 to port 2. t = 0 is the centre of the bridge-1
  positive half-cycle.

## Output capacitance: representation and fit

Scalars per device (typical, 25 degC), read through `aipe_devices` at run
time; the voltage range of Co(er) and Co(tr) is not a structured condition of
the record and is parsed from its `conditions_printed` flag:

| Device | C_oss | E_oss | Co(er), Co(tr) range |
| --- | --- | --- | --- |
| `datasheet_wolfspeed_c4ms047120k` | at 1000 V | at 1000 V | 0 to 800 V |
| `datasheet_wolfspeed_c3m0025065k` | printed as a range 0 to 600 V; taken at 600 V | at 600 V | 0 to 400 V |

(values and record ids: `results/device_scalars_checker.json`).

Law chosen by the checker, deliberately not a junction law:

    C(v) = C_inf + C_a exp(-v/V_a) + C_b exp(-v/V_b),  V_b = R V_a

with Q(v) and E(v) in closed form. The four unknowns are solved so that all
four scalars are met; the relative residual is below 1e-14 for both devices
(`sim_grid.json`, `coss_fit`). R is a free shape choice (four scalars, five
parameters); the reference run uses R = 8.

| R | device | C_inf pF | C_a pF | V_a V | C_b pF | V_b V | C(0) pF |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 8 | 800 V bridge | 55.6 | 755 | 24.3 | 241 | 194 | 1052 |
| 8 | 400 V bridge | 176.0 | 1488 | 14.1 | 407 | 113 | 2071 |
| 4 | 800 V bridge | 53.4 | 485 | 110.4 | 34 | 442 | 572 |
| 4 | 400 V bridge | 175.8 | 931 | 30.2 | 323 | 121 | 1430 |
| 20 | 800 V bridge | 55.6 | 1693 | 9.6 | 256 | 191 | 2004 |
| 20 | 400 V bridge | 176.1 | 3334 | 5.5 | 438 | 111 | 3948 |

The low-voltage capacitance differs by a factor of 3 to 4 between these
shapes while all four scalars are met exactly; the database holds nothing
that would decide between them. The solution is not unique even at fixed R
(another branch exists for the 800 V device at R = 4); the code takes the
first of a fixed list of starting points that meets the scalars.

The charge at the nominal bus voltages (800 V, 400 V) is data. At 350 V and
450 V on port 2 the charge is an interpolation or extrapolation of the law.

In the netlist the charge is a state function of the voltage: C_inf is a
linear capacitor; for the rest a B-source sets a node to 1e9 * Q_nl(v_DS), a
1 nF capacitor differentiates it and an F-source injects the current. Check on
one complete off-state switch (voltage ramp, integrals of the simulated
terminal current), `sim_sanity.json`:

| Device | integral i dt vs Co(tr) V | integral v i dt vs Co(er) V^2/2 | vs E_oss | C at C_oss voltage |
| --- | --- | --- | --- | --- |
| 800 V bridge | -0.10 % | +0.005 % | +0.008 % | +0.03 % |
| 400 V bridge | -0.10 % | +0.0004 % | +0.002 % | +0.02 % |

(tolerance 1 %; the -0.10 % is the trapezoidal post-processing of the first
steps of the ramp, not a loss of charge).

## Solver and steady state

- ngspice 42, Gear order 2, `trtol=1e6`, `reltol=1e-5 abstol=1e-7
  vntol=1e-5`, maximum step 1 ns (0.5 ns in the time-step study). `trtol=1e6`
  switches the truncation-error step control off, so the step is t_max except
  for the restart after the breakpoints of the gate sources; accuracy rests on
  the time-step study, not on the solver's error control.
- Why: with the default step control ngspice shrinks the step to resolve the
  picosecond collapse of the voltage at a hard turn-on (47 mOhm into some
  hundred pF), reaches steps where C/dt times rounding noise exceeds the
  current tolerance, and aborts with "timestep too small". 11 of 12 trial
  points failed that way, with either diode model and with linear
  capacitances. Fixed-step integration through the collapse is sufficient here
  because the quantity of interest is the voltage before the gate edge.
- Port powers: charge through each source integrated inside the circuit (F
  source into 1 uF), difference over the last period times bus voltage over
  the period. A first version averaged the sampled source current and was
  wrong by 5 to 10 W at hard-switched points (the current spike of the
  collapse is not resolved by the output points); with the in-circuit charge,
  P1 - P2 agrees with resistive conduction loss plus the charge-and-energy
  balance of the recorded turn-on voltages within 1 to 3 W at the three
  points checked by hand (400 V, 3 degrees: 17.5 W against 17.4 W; the
  remainder elsewhere is diode conduction, which was not estimated).
- Steady state: repeated transients from a period boundary. First stage 14
  periods from the lossless closed-form currents; after each stage the period
  mean of the series and of the magnetising current (zero in the symmetric
  steady state; the magnetising one decays with 45 ms otherwise) is subtracted
  from the end state; further stages of 8 periods. Converged when both means
  are below 2 mA and every turn-on voltage changes by less than 0.2 % of its
  bus between the last two periods. All 36 points converged in 2 or 3 stages;
  worst residual mean 1.8 mA (series) and 0.14 mA (magnetising); worst
  cycle-to-cycle change 3e-5 of bus and 0.7 W.
- Half-wave symmetry is not imposed. The two transition directions of a
  bridge and the two devices of a pair agree within 0.29 V at every point.
- Sampling: drain-source voltage of each incoming device, bridge current and
  diode currents at the start of the incoming devices' gate ramp (nominal gate
  instant minus 1 ns), where the channel conductance is still the off value. A
  source breakpoint puts a data point exactly there. "Diode conducting" means
  more than 50 mA.

## Sanity checks (`results/sim_sanity.json`)

1. Lossless single phase shift (capacitance removed except 1 pF per device,
   dead time 4 ns, 1 mOhm switches, L_m 1 H), 800 V, 400 V, 22.5 degrees:
   P1 = 10001.2 W, P2 = 9998.8 W against 10000 W (+0.012 %, -0.012 %); series
   current at the bridge-1 switching instant 14.262 A against 14.2857 A
   (-0.16 %); at the bridge-2 sampling instant 14.234 A against 14.149 A
   (+0.61 %; the sample lies 3 ns before the ideal instant on a slope of
   45.7 A/us, and the remaining dead time moves the bridge-1 edge by up to
   3 ns, which is 0.14 A). Tolerances 0.5 %, 0.5 %, 1 %.
2. Resonant transition with constant capacitance (35 uH, Co(tr) of the 800 V
   device, V = 800 V, e = 700 V, I0 = 3 A, 150 ns), built with the same
   charge-injection elements: maximum deviation from the closed form 0.109 V
   (1.4e-4 of V) at 1 ns steps and 0.028 V (3.5e-5) at 0.5 ns, i.e. second
   order.
3. Single-device charge and energy: table above.

## Time-step study (`results/sim_timestep.csv`)

All 36 points rerun with t_max 0.5 ns from the converged state of the 1 ns
run. Largest change of any device's turn-on voltage: 0.53 V on bridge 1
(0.067 % of 800 V, at 400 V, 0 degrees) and 0.25 V on bridge 2 (0.061 %);
criterion 1 % of bus. Largest change of P2: 1.3 W.

## Capacitance-shape sensitivity (`results/sim_grid_ratio4.csv`, `_ratio20.csv`)

14 points with partial voltage at turn-on in the reference run, R = 4 and
R = 20 against R = 8: turn-on voltage changes by at most 11 V on bridge 1
(400 V, 6 degrees: 728, 739, 740 V) and 6 V on bridge 2; P2 by at most 20 W.
With the four scalars held, the shape of the law is a small effect on this
grid.

## Things that surprised me (to be weighed in the report)

- The port power at a commanded phase shift is far from the lossless value
  wherever one bridge is hard-switched with its outgoing diodes conducting:
  that bridge's voltage edge then sits at the incoming gate (ideal + 100 ns)
  while the soft bridge's edge sits near the outgoing gate (ideal - 100 ns),
  which shifts the effective phase by up to 7.2 degrees. Examples: 350 V,
  3 degrees gives 4162 W (lossless about 1.3 kW); 450 V, 10 degrees gives
  1683 W (lossless about 5.4 kW); 450 V, 0 to 6 degrees gives negative power.
  A comparison "at equal commanded phase shift" and one "at equal power" are
  therefore different comparisons.
- At 400 V there are plateaus: 2 to 4 degrees all give 822 W and 656 to
  657 V on bridge 1; 350 V, 8 and 10 degrees give 5794 and 5795 W.
- At 400 V, 1 to 10 degrees, bridge 1 turns on at 123 to 739 V with neither
  diode pair conducting: the bridge voltage has started its swing, reversed
  and is ringing when the gate arrives. In this regime the turn-on voltage
  depends on where in the ring the gate lands. Gate ramps of 1 ns instead of
  2 ns moved the 400 V, 10 degree value from 123 V to 130 V in a trial run
  (not part of the stored results), so a timing difference of 1 ns between
  two models is worth several volts there.
- At 450 V bridge 1 is fully hard (801 V, outgoing diodes conducting) from 0
  to 15 degrees and at 3.8 V only at 22.5 degrees; at 350 V bridge 2 is fully
  hard up to 3 degrees and partial up to 8 degrees.
- Negative phase shift at 400 V is not the mirror image of positive phase
  shift (the two bridges have different devices): at -3 degrees bridge 2 is
  fully hard and bridge 1 at 7 V; at +3 degrees bridge 1 is at 656 V and
  bridge 2 soft.

## What this circuit leaves out

Everything the pre-registration names as left out, and in addition: the real
forward drop of the body diodes, finite channel current slope at turn-on (the
collapse is not resolved in time; only its charge and energy balance is
kept), any difference between typical and actual device capacitance,
temperature. The turn-on energy was not extracted per transition: integrating
v times i over unresolved output points gave values that changed by 5 to 8 %
with the time step and did not close the energy balance, so they were
removed. P1 - P2 is the reliable energy observable.

## Open points on the task definition

- C_oss of the 400 V device has no structured bias voltage in the record
  (printed as a range to 600 V); taken at 600 V. The value is consistent with
  the energy difference between 400 V and 600 V implied by E_oss and Co(er)
  (mean capacitance about 181 pF against 178 pF).
- The record stores two 25 degC R_DS(on) rows per device at the same
  conditions (typical and maximum); the typical row with the highest gate
  voltage is used.
- The database marks the manufacturer source of the datasheet-tier records
  with rights status `source_terms_restrict_reuse_no_consent`. The fallback
  file `device_scalars_checker.json` and `sim_grid.json` hold five values per
  device (C_oss, E_oss, Co(er), Co(tr), R_DS(on)) with their voltage
  conditions and record ids. Whether that is within rule 4 of `AGENTS.md` is
  for the repository owner to decide; removing the fallback file only costs
  the ability to rerun without the database.
- "Outgoing devices' body diodes conducting" and "zero-voltage switched" are
  recorded separately; the 5 % threshold is not applied here, the voltages
  are stored as simulated (about -0.9 V when the incoming diode conducts).
- What a human has reviewed: nothing yet.

## Phase 2 (recomputation of the claims)

The report is `report.md`. Scripts are in `check/`, one command each (listed
at the end of the report); their outputs are `results/check_*.json` and
`results/check_scans.csv`. Order of work: closed forms and all circuit runs
were finished and written to files before any builder result file was opened;
`check/compare_builder.py` is the only script that reads builder files, and
it reads CSV results only.

Things learned in phase 2 that are not in the tables of the report:

- Boundary scans: 17 coarse points per configuration at 2 ns, 9 fine points
  per bracket at 1 ns. Above every reported boundary all scanned points up to
  24 degrees are soft.
- The circuit's boundary is lower than the model's in all eleven finite
  comparisons (5 to 192 W). The 198 ns free interval of the checker's gate
  ramps would explain about 70 W of it; not tested.
- Power against commanded phase shift has flat and steep ranges (425 V: 2.70 kW
  at 12 degrees, 6.17 kW at 13.5 degrees). In the forward direction at 375 V
  the power at 0 degrees is already 3.04 kW.
- `results/sim_sanity_subset.json` was left by a `--subset` run that the
  checker did not start in phase 2; it is a by-product and can be removed.
