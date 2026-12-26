# Pre-registration: 002 Soft-switching range of the 10 kW dual active bridge

Committed before the first result. Changes go under "Deviations" with a date.

No model of this topic has been run at the time of this commit. Two things were
done while planning and are disclosed here: (i) the tool documentation and the
device records were read; (ii) a hand estimate from the closed form of
section "Sanity anchor" was made for the nominal voltage (minimum switching
current of the leading bridge about 3 A, i.e. a boundary of the order of 2 to
3 kW). The thresholds below were set knowing that order of magnitude and
nothing else.

## Question

For the 10 kW, 800 V to 400 V, 100 kHz dual active bridge of the AIPE reference
design (AIPE-Workflows `examples/dab-10kw`: turns ratio 2, 35 µH total
primary-referred series inductance, 200 ns dead time, Wolfspeed C4MS047120K on
the 800 V bridge and C3M0025065K on the 400 V bridge) under single-phase-shift
modulation: where on the plane of power and port-2 voltage does each bridge lose
zero-voltage switching once the charge of the device output capacitance and the
dead time are counted, and how far is that boundary from the current-direction
condition the design tools use?

That soft switching needs charge and not only current direction is textbook
knowledge and is not the claim. What is asked is the map for this design, the
distance between the tool's criterion and it, and the design consequence.

## Hypothesis

H1. For the leading bridge (the 800 V bridge for power flow from port 1 to
port 2) the current-direction condition is optimistic: it calls the bridge
soft-switched down to zero power at matched voltages, whereas the charge the
four output capacitances need and the work done against the other bridge's
voltage set a minimum switching current, hence a minimum power.

H2. For the lagging bridge the current-direction condition is close to the
charge-based boundary at a given power, because the series inductance sees the
sum of both bridge voltages during that bridge's dead time and drives the
transition.

H3. Single-phase-shift modulation cannot keep all eight switches soft-switched
over 350 V to 450 V down to light load with any dead time, series inductance or
turns ratio that still delivers rated power; the hardware choices only move the
boundary.

## Criteria compared

Stated per bridge; in single phase shift both legs of a bridge commutate
together and the series current passes through both, so one transition moves
the bridge voltage by twice the bus voltage and moves the charge 2·Q_oss(V_bus)
through the bridge terminals (four devices, two charged and two discharged).

- **A, current direction (the baseline, the tool's criterion).** Sign of the
  series current of the lossless model at the ideal switching instant, exactly
  as `aipe-electrical dab-sps` v0.6.0 reports it
  (`*_zvs_current_direction_ok`). No dead time, no capacitance.
- **B, energy.** Energy stored in the series inductance at the ideal switching
  instant against the energy the capacitances need. Two forms, both reported:
  B1, the stored-energy form used in design practice, ½·L·I² ≥ 4·E_oss(V_bus)
  with the device's stored energy; B2, the charge-work form that follows from
  the energy balance of the transition with voltage-dependent capacitance and
  no time limit, ½·L·I² ≥ 2·Q_oss(V_bus)·V_other for a transition the other
  bridge's (referred) voltage opposes, and I > 0 for one it assists. Currents
  from the lossless model as in A. Secondary quantities are referred to the
  primary.
- **C, charge within the dead time (the method under test).** The resonant
  transition solved in time: states are the series-inductor current, the
  magnetising current and the two bridge voltages; the output capacitance of
  each device is voltage-dependent; the incoming devices are gated on one dead
  time after the outgoing devices are gated off; body diodes clamp at the
  rails. The periodic steady state is found for a commanded phase shift (gate
  pattern of bridge 2 delayed against bridge 1; dead time centred on the ideal
  instant, the convention of `aipe_electrical` gating), and power is the
  resulting port power, so that the dead-time effect on power at a given phase
  shift is included. A device counts as zero-voltage switched if its
  drain-source voltage at its gate turn-on is at most 5 % of its bus voltage.

Tuning: none of the three has free parameters. The capacitance model is common
to B and C. A gets exactly the tool's own computation.

## Capacitance model and its data limit

The AIPE Semiconductor Database v3.6.0 holds no output-capacitance curve for
any device (its own coverage report lists capacitance against voltage as
missing for all canonical records). For the two devices it holds four scalars
each in the datasheet tier: C_oss at one voltage, E_oss at one voltage, and the
energy-related and time-related capacitances over a stated voltage range. No
curve is read from a datasheet figure (rule 4). The voltage dependence is
therefore a parametric junction-capacitance law fitted to those scalars,
C(v) = C_j0 / (1 + v/V_j)^m + C_lin, read through the database tool at run
time. The time-related capacitance fixes the charge at its stated voltage, which
is the nominal bus voltage of each bridge, so the charge at the nominal point
is data and the fit only interpolates the path and extrapolates to other
voltages. The spread between admissible fits (with and without the constant
term, exponent free or 0.5) is carried as model-form uncertainty.

## Plane and metric

Plane: port power from 100 W to 10 kW in both directions (port 1 to port 2 is
the primary map; the reverse direction is computed with the same code and
reported), port-2 voltage 350 V to 450 V (the range the reference design
names), port-1 voltage 800 V. Port-1 voltage 700 V is a sensitivity, not a
second plane.

Metrics, each with its unit:

1. Boundary power P_b(V2) in W for each bridge under A, B1, B2 and C: the
   lowest power above which every device of the bridge is zero-voltage
   switched.
2. Fraction of the plane (uniform in power and in voltage, forward direction)
   in which all eight switches are called soft-switched, under each criterion,
   in percent of the plane.
3. Drain-source voltage left at gate turn-on in V, per bridge, over the plane,
   and the energy dissipated at that turn-on in J from the charge and energy
   balance: E = E_oss(V_r) + V_bus·[Q(V_bus) − Q(V_bus − V_r)] − [E_oss(V_bus)
   − E_oss(V_bus − V_r)] per leg per transition (equal to Q_oss·V_bus when
   fully hard). Where the body diode of the outgoing device still conducts at
   turn-on, the database's turn-on energy at that voltage and current is used
   instead and labelled an estimate from a manufacturer model.
4. Resulting change of converter loss in W and of efficiency in percentage
   points at light load against the assumption "turn-on loss is zero under
   zero-voltage switching", with the remaining losses (conduction, turn-off
   from the database evaluation; magnetics from the reference design's
   recorded result) held as the tool chain gives them. Stated as an estimate.

Sensitivities (boundary power at 400 V and the plane fraction): dead time 50 ns
to 400 ns; series inductance 25 µH to 50 µH at constant rated power capability
check; turns ratio 1.8 to 2.2; magnetising inductance (reference design:
placeholder 1 mH, FEM value 5.18 mH; both, and none) and on which side of the
series inductance it sits; added linear capacitance per switching node 0 to
200 pF (stand-in for transformer, layout and heat-sink capacitance, which no
source here quantifies).

Uncertainty of a boundary: deterministic corner band over output charge ±20 %
(assumed: the source gives typical values only), dead time ±20 ns, series
inductance ±5 %, the capacitance model forms, and stray capacitance 0 to
100 pF per node. The band is reported with what dominates it. A difference
between criteria inside this band is reported as no difference.

Nothing here is stochastic; the seed rule does not apply. The fits are
deterministic least-squares problems.

## Baseline

Criterion A as computed by `aipe-electrical` v0.6.0 itself (not a
re-implementation), and criterion B. Both are evaluated on the same grid as C.

## Data

| Data set | Source | Version or commit | Licence | Use | Held out |
| --- | --- | --- | --- | --- | --- |
| Reference design parameters | AIPE-Workflows `examples/dab-10kw` (`specification.yaml`, `level2-circuit-spec.yaml`, `README.md` reconcile table) | v0.5.1, `e0d11fb` | MIT | Converter parameters, dead time, device choice, magnetising inductance | no |
| Device scalars C_oss, E_oss, Co(er), Co(tr), R_DS(on) | AIPE Semiconductor Database, datasheet-tier records `datasheet_wolfspeed_c4ms047120k`, `datasheet_wolfspeed_c3m0025065k` (release data asset) and the candidate records of the same parts | v3.6.0, `1976a27` | rights not established (database statement); read through the tool, a handful of scalars cited, no curve or table copied | Capacitance fit | no |
| Device loss model (conduction, E_on, E_off) | same database, canonical records `wolfspeed_c4ms047120k`, `wolfspeed_c3m0025065k` (manufacturer PLECS model data) | v3.6.0 | redistribution on the repository owner's determination; used through the tool, not copied | Loss baseline | no |
| Analytical model and Level 2 circuit | AIPE Electrical Design | v0.6.0, `31d76ee` | MIT | Baseline A, sanity anchor, linear-capacitance circuit comparison | no |
| Publisher's statement on a 10 kW design of the same kind | AIPE-Workflows `examples/dab-10kw/references/tida-010054-fact-sheet.md` | v0.5.1 | AIPE's own fact sheet of a published design guide | External anchor | no |
| Switched circuit simulation with voltage-dependent capacitance | written and run by the checker, independently | this topic, `review/` | CC BY 4.0 | Confirmation | yes |

The confirmation grid is fixed here, before any run, in terms of the commanded
phase shift so that it does not depend on the builder's outputs: commanded
phase shift 0°, 1°, 2°, 3°, 4°, 5°, 6°, 8°, 10°, 15°, 22.5° at port-2 voltages
350 V, 400 V and 450 V (33 points), and −3°, −6°, −10° at 400 V (3 points).
The checker's simulation is compared with criterion C once, after the method
is frozen at a commit named in the comparison. Disagreements are published.

## Thresholds

"The current-direction condition is misleading" for this design:

- Confirmed if, in the forward plane, the fraction called soft-switched for all
  eight switches by A exceeds that by C by at least 10 percentage points, or
  the boundary power of either bridge under C at 400 V exceeds that under A by
  at least 1 kW (10 % of rated power), and in either case the difference
  exceeds the uncertainty band of C.
- Refuted if the fraction differs by less than 3 percentage points and the
  boundary power of both bridges differs by less than 300 W at every voltage of
  the plane.
- Inconclusive otherwise, or if the uncertainty band of C covers both
  outcomes.

Loss consequence "material": the added turn-on loss lowers the efficiency by at
least 0.5 percentage point at some point with power of at least 1 kW where A
reports zero-voltage switching. "Immaterial": below 0.1 percentage point at
every such point. Otherwise "modest".

Circuit confirmation of C (checker's simulation against the prediction):

- Confirmed if the drain-source voltage at turn-on agrees within 10 % of the
  bus voltage (80 V and 40 V) at no fewer than 90 % of the grid points for each
  bridge, the port power agrees within 3 % of rated power at every grid point,
  and the power at which each bridge crosses the 5 % line, interpolated along
  the grid at each voltage, agrees within 300 W.
- Refuted if fewer than 70 % of the points agree within 10 % of the bus
  voltage, or a boundary differs by more than 1 kW.
- Inconclusive otherwise.

Time step: halving the maximum time step of the circuit simulation, and the
tolerance of the model's integrator, must change every drain-source voltage at
turn-on by less than 1 % of the bus voltage and every boundary power by less
than 50 W; otherwise the step is refined until it does or the result is
reported as not converged.

## Sanity anchor

Reproduced before any new claim and recorded in `results/`:

1. The analytical model of `aipe-electrical` v0.6.0 at the rated point: 10 kW
   at 22.5°, switching currents of both bridges 100/7 A (14.2857 A), maximum
   power 22 857 W. The model of criterion C with zero capacitance and zero dead
   time must return these within 1e-6 relative.
2. The closed form of the resonant transition for a constant capacitance:
   bridge voltage u(t) − e = (V − e)·cos(ω0·t) − Z0·I0·sin(ω0·t) with
   Z0 = √(L/C), ω0 = 1/√(L·C), and the minimum current
   I_min = √(4·C·V·e/L). The integrator must reproduce u(t) within 1e-4 of the
   bus voltage and I_min within 0.1 %.
3. The Level 2 circuit of `aipe-electrical` (linear energy-equivalent
   capacitance, dead time) at the nominal point and at three light-load points:
   criterion C run with the same linear capacitance must give the same
   drain-source voltage before turn-on within 5 % of the bus voltage. This
   circuit was not written by this topic.

External anchor, a statement by its publisher and not a measurement of AIPE:
the fact sheet states for the published 10 kW design (turns ratio 1.6, 35 µH,
200 ns, magnetising inductance 720 µH, C3M0075120K and C3M0030090K) that at
800 V, 450 V and 6.5 A the port-2 bridge hard-switches under single phase
shift. Criterion C, given that design's parameters, is run at that point and
its answer is reported next to the statement, whichever way it falls. The
published design's losses, layout and control are not modelled, so agreement
would be weak support and disagreement would be reported with the candidate
reasons.

## Validity envelope

800 V port 1 (700 V as a sensitivity), 350 V to 450 V port 2, 100 kHz, 100 W to
10 kW, both directions, single phase shift, steady state, stiff ports,
junction-temperature dependence of the capacitance neglected (the source gives
25 °C values only).

Included in C: voltage-dependent output capacitance of the eight devices, dead
time, the series inductance, the magnetising inductance on one side, body-diode
clamping (ideal), half-wave symmetric steady state.

Left out, in C and in the confirming circuit alike, so that their agreement
says nothing about these: conduction loss during the transition and its effect
on the operating point, channel turn-off dynamics and the gate-drain
capacitance separately from C_oss, common-source and power-loop inductance,
gate-drive timing spread and its temperature drift, transformer winding and
inter-winding capacitance (only a lumped linear stand-in as a sensitivity),
body-diode reverse recovery (only through the database's turn-on energy where
the diode conducts), temperature, DC-link ripple, the split of leakage between
the windings. Loss statements are limited to what the charge and energy balance
supports; anything beyond is called an estimate. Other modulation schemes are
not studied; they are named as the next topic.

## Time box

At most 5 million tokens of agent work including sub-agents, one session. If
the model and the independent circuit cannot be brought to a converged
comparison within it, the topic is closed as inconclusive and says why.

## Deviations

2026-12-25, all recorded after the first full run and before the topic page:

1. Power axis. Under criterion C the power at a commanded phase shift departs
   strongly from the lossless value wherever a bridge is hard-switched (the
   effective phase shifts by up to the dead time), and forward power is reached
   at negative commanded phase shifts at 350 V. The commanded phase shift is
   therefore swept from -34 degrees to +34 degrees (sensitivities: -16 to +45
   degrees in 0.5 degree steps) and results are mapped to the transferred
   power (mean of bridge voltage times bridge current). Where the power does
   not move with the commanded phase shift, the first phase shift that reaches
   a power is used.
2. Loss where a body diode still conducts at turn-on. The database tool
   evaluates its turn-on energy only for events that its input marks hard by
   current direction. At those points the tool's own turn-on loss is kept and
   no loss is added. Where criterion C finds a conducting diode but the tool's
   input marks the event soft, the capacitive balance is used and is a lower
   bound.
3. Efficiency. The series inductor has no design in the reference design, so
   its loss is not in the estimate; the transformer loss is the reference
   design's recorded value with the copper part scaled by the square of the
   current. At 450 V the tool extrapolates the manufacturer model of the 650 V
   part beyond its 400 V envelope (flagged per row).
4. Sanity anchor 3. The summary value of the tool's Level 2 circuit is sampled
   after the channel has begun to conduct and cannot serve; the drain-source
   voltage is read from that circuit's waveform instead (largest value in the
   30 ns before the gate crosses 7.5 V).
5. Sanity anchor 2 is evaluated for the other bridge held at the voltage the
   transition starts from; the closed form is the pre-registered one with that
   value of e.
6. Uncertainty band. One factor at a time and six combined corners instead of
   a full factorial. The first full run had four corners; two were added after
   it showed that the extremes lie at mixed corners (high charge with short
   dead time, and the reverse). The band reported is the wider one.
7. External anchor. The database holds no capacitance scalars for the
   published design's port-2 device; the AIPE design's capacitances scaled by
   0.5, 1 and 2 stand in, and the magnetising inductance is tried on either
   side and absent.
8. The reverse power direction is reported as boundaries of criterion C only
   (no separate sensitivities or loss table).
9. The checker's circuit uses a 2 ns gate ramp, so its interval between the
   end of turn-off and the start of turn-on is 198 ns.
