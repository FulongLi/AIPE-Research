# Review report: 002 Soft-switching range of the 10 kW dual active bridge

Written by the checker, an automated agent in a context separate from the
builder's. No person has reviewed this report. Nothing was built or measured;
every number of the checker below is an analysis or a circuit-simulation
result.

## What was checked and by which route

The checker did not read, import or run the builder's code under `src/`. It
received the claims as text, read the raw inputs itself (reference design in
AIPE-Workflows v0.5.1, device scalars through `aipe_devices` of the AIPE
Semiconductor Database v3.6.0) and recomputed first; the builder's result
files were opened only afterwards, to compare.

| Route | What it is | Files |
| --- | --- | --- |
| Circuit | Switched ngspice 42 circuit written by the checker: eight switches, charge-defined output capacitance with the checker's own law (constant plus two exponentials, not the builder's junction law), smooth diode clamp, 200 ns dead time, in-circuit port-charge integration, steady state by repeated transients. Fixed step 1 ns, verified against 0.5 ns. | `sim/`, `results/sim_*.{csv,json}`, `notes.md` |
| Boundary search | Same circuit, commanded phase shift scanned in 1.5° steps and then in 0.19° steps inside the bracket; boundary = port-2 power at the 5 % line | `check/boundaries.py`, `results/check_boundaries.json`, `results/check_scans.csv` |
| Closed form | Lossless single-phase-shift currents (with the magnetising current in the bridge-2 current), criteria A, B1, B2, plane shares, turn-on loss from the charge and energy balance; own derivation, own code | `check/closed_form.py`, `results/check_closed_form.json` |
| Waveforms, loss balance, anchor run | Same circuit | `check/mechanism.py`, `results/check_mechanism.json` |
| Existing tool | `aipe-electrical` v0.6.0 Level 2 run by the checker, summary against waveform | `check/level2_summary.py`, `results/check_level2_summary.json` |
| Comparison | Builder's `results/grid_prediction.csv`, `boundaries.csv`, `sensitivities.csv` against the above | `check/compare_builder.py`, `results/check_comparison.json`, `results/check_plane_c.json` |

Sanity anchors of the checker's circuit (`results/sim_sanity.json`): lossless
rated point 10 kW within 0.012 %, switching current 14.2857 A within 0.16 %;
resonant transition against the closed form within 1.4e-4 of the bus voltage;
single-device charge and energy against the four scalars within 0.1 %.
Time step: 1 ns against 0.5 ns changes no turn-on voltage by more than
0.067 % of bus on the 36 grid points.

## Claims: builder, checker, difference, verdict

Tolerance used for "agree" on boundaries: 300 W, the pre-registered tolerance
of the circuit confirmation. Power is port-2 power of the circuit.

| # | Claim | Builder | Checker | Difference | Verdict |
| --- | --- | --- | --- | --- | --- |
| 1 | Boundary of the 800 V bridge, 400 V, 200 ns | 5.23 kW (model) | 5.15 kW (circuit, crossing at 11.10°) | -72 W | agree |
| 2 | Same, dead time 100 ns | 2.20 kW | 2.18 kW | -12 W | agree |
| 2 | Same, 150 ns | 3.20 kW | 3.01 kW | -192 W | agree within 300 W; the largest difference found |
| 2 | Same, 300 ns | 8.49 kW | 8.49 kW | -5 W | agree |
| 3 | Boundary of the 400 V bridge, 400 V | 0.83 kW | 0.82 kW | -11 W | agree |
| 3 | Boundary of the 400 V bridge, 350 V | 5.88 kW | 5.79 kW | -81 W | agree |
| - | Boundary of the 400 V bridge, 375 V (not a headline claim) | 4.00 kW | 3.94 kW | -61 W | agree |
| - | Boundary of the 800 V bridge, 425 V (not a headline claim) | 7.87 kW | 7.82 kW | -53 W | agree |
| 4 | 450 V: 800 V bridge not soft anywhere up to 10 kW | none below 10 kW | crossing at 10.33 kW | - | agree |
| 4 | 450 V, 10 kW: turn-on voltage of the 800 V bridge | 86 V | 91 V | +5 V (0.6 % of bus) | agree |
| 5 | Rule A at 400 V: no boundary above 100 W, either bridge | none | none | - | agree |
| 5 | B1 at 400 V, 800 V bridge / 400 V bridge | 1.94 / 1.34 kW | 1.929 / 1.333 kW | -9 / -5 W (builder's values lie on a 25 W grid) | agree |
| 5 | B2 at 400 V, 800 V bridge | 2.46 kW | 2.454 kW | -9 W | agree; the form is right (see below) |
| 5 | Rule A at 350 V, 400 V bridge | 4.49 kW | 4.480 kW | -8 W | agree |
| 5 | Rule A / B2 at 450 V, 800 V bridge | 5.39 / 7.71 kW | 5.397 / 7.706 kW | +9 / -6 W | agree |
| 6 | Plane share, A / B1 / B2 | 74 / 58 / 61 % | 74.3 / 58.1 / 60.8 % on the builder's node grid; 75.5 / 59.4 / 61.9 % on a fine grid | 0 on the same grid; +1.2 points from quadrature | agree; see remark 1 |
| 6 | Plane share, C | 38 % (band 30 to 48 %) | 38 % (trapezoid) to 39 % (Simpson) from circuit boundaries at five voltages | 0 to +1 point | agree; the checker's estimate is coarse |
| 7 | Formula for the turn-on loss of a leg | E_leg = Eoss(Vr) + V[Q(V) - Q(V - Vr)] - [Eoss(V) - Eoss(V - Vr)] | same, derived independently | - | agree |
| 7 | Fully hard, 800 V bridge / 400 V bridge at 350 V | 34.8 / 17.7 W | 34.82 / 17.70 W | 0 | agree (the first is database charge only; the second depends on the law at 350 V) |
| 7 | 400 V, 1.0 kW | 690 V, 19.7 W | 694 V, 19.6 W (circuit voltage, checker's law) | +4 V, -0.1 W | agree |
| 7 | 400 V, 2 kW | 757 V, 27.2 W | 753 V, 25.2 W; formula at 757.5 V: 25.2 to 27.6 W over the checker's three shapes | -4 V, -2.0 W | voltage agrees; loss agrees only within the capacitance-shape spread, see remark 2 |
| 7 | 400 V, 3 kW | 635 V, 15.7 W | 627 V, 15.5 W | -8 V, -0.2 W | agree |
| 7 | Circuit's P1 - P2 against the balance | - | 400 V, 3°: 17.51 W loss, 0.37 W resistive, 17.04 W from the balance; 6.5°: 29.0, 2.7, 25.7 W; 8°: 16.8, 6.7, 9.2 W | remainder 0.1 to 0.9 W (diode conduction) | consistent; see remark 3 |
| 8 | Mechanism: swing completes, current reverses at about 45.7 A/µs inside the dead time, voltage falls back | as stated | confirmed for 8° to 13° at 400 V: swing done after 56 to 31 ns, slope -45.8 A/µs, zero crossing after 125 to 190 ns, then fall-back; at 15° no reversal before the gate | - | agree, with two qualifications, see remark 4 |
| 9 | Tool summary `v_ds_before_turn_on` about 1 V where the waveform shows about 280 V | 275 V against about 1 V | summary 1.27 V, all eight switches flagged soft; waveform 218 V 10 ns before, peak 276 V 2 ns before the 7.5 V gate crossing | +1 V | agree (8° only; 5° and 10° not run) |
| 10 | Fact sheet says what it is cited for | cited | read: turns ratio 1.6, 35 µH, Lm 720 µH, dead time 200 ns, "at 800 V/450 V/6.5 A secondary hard-switches with SPS" | - | agree |
| 10 | Model with those parameters: port-2 bridge hard at 2925 W | hard in 9 of 9 variants | one variant (Lm on the transformer side, AIPE devices, charge x1): 437 V of 450 V at 2969 W (0°), 293 V at 3.76 kW, soft from 4.08 kW | builder's variant with the inductance on the port-2 side, charge x1: 436 V at 2925 W | agree; weak support only (not that design's devices) |
| C8 | Grid of 36 points: share within 10 % of bus | 100 % / 97 %, largest 2.0 % / 11.6 % | 36 of 36 / 35 of 36, largest 1.99 % / 11.6 % (350 V, 8°: 60 V model, 19 V circuit) | 0 | agree |
| C8 | Port power on the grid | within 0.7 % of rated | 0.59 % against the circuit's port-1 power, 0.96 % against port-2 power | - | agree with the 3 % threshold; the 0.7 % figure depends on the port taken |
| C8 | Soft or not at the 5 % line, both bridges, 36 points | - | 72 of 72 classifications equal | - | agree |

Remarks.

1. The builder's shares for A, B1 and B2 are reproduced exactly on a node grid
   of 100 W by 5 V with every node weighted equally. That weighting counts the
   edge voltages 350 V and 450 V, where the soft share is lowest, as full
   cells. On a fine grid the shares are 1.2 points higher. The same bias
   presumably applies to the 38 % of C. It does not touch any threshold.
2. The loss formula needs Q and Eoss at V - Vr, i.e. at 40 to 110 V on the
   800 V device, where the database fixes nothing and the laws differ. With
   the four scalars held, the checker's three shapes give 25.2, 25.7 and
   27.6 W at 757.5 V; the builder's law gives 27.2 W. The claim "27 W at 2 kW"
   should carry about ±1.5 W for the shape alone. The builder's stated loss
   band (13 to 35 W at 2 kW) covers this.
3. The balance is an identity of charge and energy; the checker's circuit
   obeys it to within the diode conduction loss. That shows the circuit and
   the formula account for the same energy. It does not show that a real
   device dissipates this amount: overlap of channel current and voltage,
   reverse recovery and gate-drain feedback are in neither.
4. Qualifications to the mechanism claim. (a) Below about 7° at 400 V the
   swing of the 800 V bridge does not complete at all (at 6° node a stops at
   274 V and returns), so "first completes, then reverses" describes the
   upper part of the hard region only. (b) The rule "current at the switching
   instant >= slope x (dead time - swing time)" is conservative by about one
   degree: at 12° the current at gate-off is 7.30 A against 7.66 A required
   by the rule, the current reverses 23 ns before the gate, and the voltage
   has fallen back by only 13.7 V, which is soft by the 5 % line. The rule
   would put the boundary near 5.8 kW; model and circuit put it at 5.2 kW.
   "Roughly" in the claim is justified, "equal to" would not be. At 100 ns
   the boundary (5.1°) lies where the swing itself takes most of the dead
   time (84 ns at 6°), so there it is the swing time, not the reversal, that
   binds.

Derivation of B2 (checker). During one transition of bridge 1 the series
current passes through both legs; each leg moves the charge 2·Q(V1) through
the bridge terminals (one device charged, one discharged), the bus supplies
and takes back equal energy and the stored capacitor energy is the same
before and after, so the bridge terminals do no net work. The series
inductance then loses exactly the work done against the other bridge's
referred voltage, n·V2 times the charge 2·Q(V1). Completion with the current
not yet reversed needs ½·L·I² >= 2·Q(V1)·n·V2. For the lagging bridge the
other bridge's voltage has the assisting sign and only the direction of its
own current matters. The form is correct for a lossless transition without a
time limit; it says nothing about the dead time, which is what sets the
boundary here.

## Disagreements

None beyond tolerance. The points where the two numbers differ visibly:

- Dead time 150 ns, 400 V, 800 V bridge: 3.20 kW (model) against 3.01 kW
  (circuit), 192 W. Inside 300 W, but three times the difference at 100, 200
  and 300 ns. 150 ns is where the swing time and the reversal exchange roles
  (remark 4), and the result is most sensitive to nanosecond timing there.
- 350 V, 8°: 60 V (model) against 19 V (circuit) on the 400 V bridge, 11.6 %
  of bus; both sides call it not soft.
- Loss at 2 kW: 27.2 W against 25.2 W (remark 2).
- Plane shares A, B1, B2: correct on the builder's grid, 1.2 points low
  against a converged quadrature (remark 1).
- The message that handed over the claims quoted the band of the 400 V
  boundary of the 800 V bridge as 4.0 to 5.9 kW and of the plane share as 33
  to 41 %. `results/uncertainty.json` and `claims.md` say 3.3 to 6.5 kW and
  30 to 48 %. The repository files are consistent with each other; the
  narrower figures appear nowhere in them.

## Pre-registered thresholds against the outcome

**"The current-direction rule is misleading": confirmed, in the checker's
view as well.** Either condition suffices and both hold with the checker's
own numbers: share of the plane 75 % (A) against 38 to 39 % (C from the
circuit), a difference of about 36 points against a required 10; and at 400 V
rule A has no boundary while the circuit puts it at 5.15 kW, against a
required 1 kW. Both exceed the builder's band of C (30 to 48 %; 3.3 to
6.5 kW). The checker did not recompute that band. It is plausible in its main
term: the checker's dead-time runs give 2.2, 3.0, 5.2 and 8.5 kW at 100, 150,
200 and 300 ns, i.e. 33 to 43 W per nanosecond around 200 ns, which is 0.7
to 0.9 kW for ±20 ns.

**"Loss consequence material": confirmed for the stated threshold, with a
caveat on what is shown.** The threshold is 0.5 point at 1 kW or more where A
reports soft switching. At 400 V and 1 kW the checker finds 19.6 W of
turn-on loss from the balance, 1.9 % of the transferred power, whatever the
other losses are. The efficiency figures themselves (tool chain losses,
transformer loss) were not checked. The loss is a capacitive balance, not a
switching-loss measurement; real turn-on loss at 690 V would be larger.

**"Circuit confirmation of C": confirmed by the letter of the
pre-registration; the third criterion as executed is weak, and the checker's
fine scans supply what it lacks.**

- Share within 10 % of bus: 100 % and 97 %, required 90 %. Recomputed by the
  checker with the same result.
- Port power within 3 % of rated: at most 0.96 %. Recomputed.
- Boundaries "interpolated along the grid" within 300 W: `confirmation.json`
  reports at most 84 W. Three of its six entries are not boundaries (350 V
  bridge 1, 450 V bridge 2: the bridge is soft at every grid point and the
  entry is the lowest grid power; 450 V bridge 1 is an interpolation between
  15° and 22.5° across a 6.7 kW gap). The entry for 400 V bridge 1 is
  6.11 kW (model) against 6.15 kW (circuit), while the boundary itself is at
  5.2 kW: the coarse grid misplaces it by 0.9 kW for both alike. Like is
  compared with like, so the small differences are real evidence that the two
  agree on the grid, but they are not evidence about the boundary power. The
  checker's finely resolved boundaries are: -72 W, -11 W, -81 W at the
  pre-registered voltages, -61 W and -53 W at 375 V and 425 V, and -12, -192,
  -5 W for other dead times. With these the criterion is met in substance.
- Sign of the differences: the circuit's boundary is lower than the model's
  in all eleven finite cases (5 to 192 W). That is a small systematic offset,
  not scatter. Candidate causes on the circuit's side, none tested: the
  198 ns free interval between the 2 ns gate ramps instead of 200 ns (about
  -70 W by the sensitivity above), on-resistance and winding resistance, the
  0.8 V diode knee, port-2 power instead of link power.

The comparison at equal commanded phase shift is the right one for a
model-against-circuit check, because both take the phase shift as input. It is
not the comparison a user of the map makes, who reads it at a power. The two
differ strongly here: the circuit's power at a commanded phase shift deviates
from the lossless value by up to several kilowatts (350 V, 3°: 4.16 kW against
1.3 kW lossless), power is flat over ranges of phase shift (400 V, 2° to 4°:
822 W; 350 V, 8° to 10°: 5.79 kW) and steep elsewhere (425 V: 2.70 kW at 12°,
6.17 kW at 13.5°; 450 V: 5.09 kW at 16.5°, 8.57 kW at 18°). The model
reproduces the powers on the grid within 1 % of rated, so this is not a
disagreement, but two consequences are not stated prominently in the topic
page: at 375 V and below, powers under about 3 kW need a negative commanded
phase shift in the forward direction (circuit: 3.04 kW at 0°, 375 V), and in
the steep ranges a small change of phase shift moves the operating point
across kilowatts, so a boundary quoted in watts there is sharp in phase shift
and soft in power.

## What was not checked

- The uncertainty bands (`uncertainty.json`) and all sensitivities other than
  the dead time (series inductance, turns ratio, magnetising inductance and
  its side, added node capacitance, 700 V on port 1); claim C6; the soft
  shares at other dead times; "75 ns to 125 ns within 0.25 kW of the best".
- The efficiency figures, the tool chain's loss evaluation and the
  transformer loss in `efficiency.csv`; the hardware hand-over
  (`HARDWARE-STAGE.md`, `hardware_predictions.csv`); the figures; the tests.
- The reverse power direction beyond three grid points at 400 V. The claim
  that it "mirrors the forward one with the roles of the bridges exchanged"
  is not exact in the circuit: at -3° bridge 2 is fully hard and bridge 1 at
  7 V, at +3° bridge 1 is at 656 V and bridge 2 soft (the devices differ).
- The Level 2 anchor at 5° and 10°, and the model run with linear
  capacitance.
- The builder's sanity anchors (C11) as executed by the builder. The checker
  ran its own versions on its own circuit.
- The code under `src/` was not read. Whether `claims.md` numbers are what
  `src/` produces with one command was not verified by the checker.

## What model and circuit both leave out

Agreement between the two says nothing about these, because neither has
them: gate-drain capacitance and channel dynamics, turn-off delay and
gate-driver propagation (the effective dead time), common-source and loop
inductance, transformer, layout and heat-sink capacitance, reverse recovery
and the real body-diode drop, temperature dependence of the capacitance,
DC-link ripple, leakage split, device-to-device spread. The agreement shows
that two independently written solvers of the same idealised problem give the
same answer. It is not a validation.

## The checker's own doubts

1. **Common inputs.** Both sides take the same eight capacitance scalars from
   machine-transcribed datasheet-tier records that no person has reviewed. A
   transcription error would pass through both. The voltage range of Co(er)
   and Co(tr) is not a structured field; both sides had to read it from a
   free-text flag. For the 400 V device C_oss is printed over a range to
   600 V and was taken at 600 V by the checker.
2. **Port-2 charge off 400 V is model.** Co(tr) fixes the charge of the 400 V
   device at 400 V only. The 350 V and 450 V rows of the map rest on the law.
   The agreement there (81 W at 350 V) is between two laws that meet the same
   scalars, not between a law and data.
3. **Capacitance shape.** With the four scalars held, shapes whose
   low-voltage capacitance differs by a factor of 3 to 4 move the circuit's
   turn-on voltages by at most 11 V and the power by at most 20 W on 14
   partial-voltage points (`results/sim_grid_ratio*.csv`). The shape is a
   minor term for the boundary and a visible one for the loss (remark 2).
4. **The 5 % line.** Near the boundary the turn-on voltage of the 800 V
   bridge falls by 30 to 80 V per degree at 400 V (circuit: 123 V at 10°,
   44 V at 11°, 13.7 V at 12°; 4.62, 5.11 and 5.57 kW). A line at 10 % of bus
   instead of 5 % would put the boundary about 0.3 kW lower, a line at 2 %
   about 0.4 kW higher. The headline 5.2 kW is tied to the 5 % convention.
5. **Nanosecond timing in the fall-back regime.** Where the bridge voltage is
   ringing when the gate arrives, the turn-on voltage depends on where in the
   ring the gate lands. In a trial of the checker, 1 ns gate ramps instead of
   2 ns moved 400 V, 10° from 123 V to 130 V. Real gate-drive timing spread
   is tens of nanoseconds. The builder's ±20 ns dead-time term (the dominant
   one, ±0.7 kW) is the right place for this; the point is that the effective
   dead time of the hardware is the first thing to measure, as the topic's
   own "what would change the conclusion" says.
6. **Rule 4 of `AGENTS.md` and the device scalars.** The database marks the
   manufacturer source of both records `source_terms_restrict_reuse_no_consent`
   and asks not to republish the values as a data set. The repository now
   holds the scalars twice, in `results/device_scalars.json` (builder) and
   `review/results/device_scalars_checker.json` and `sim_grid.json`
   (checker): four capacitance values per device with record ids, in the
   checker's files also one on-resistance. Rule 4 allows nothing "beyond what
   the AIPE Semiconductor Database already publishes under its stated
   rights". Whether these few cited typical values are within that is a
   decision for the repository owner, not
   for either agent. If the answer is no, the fallback files can be deleted
   and the runs made to require the database asset; no result depends on the
   files being present.
7. **Independence.** The checker's circuit files were written before any
   builder result was read, and the builder states the model was frozen
   before the circuit results were seen. The checker cannot verify the second
   statement beyond noting that `git status` showed uncommitted changes to
   `src/compare.py`, `src/figures.py` and `src/run_all.py` (not `model.py`)
   while this review ran.
8. **Wording.** The topic page and `claims.md` use "the model predicts" and
   "circuit simulation" and state that nothing was measured. "Confirmed" in
   C4 and C8 refers to pre-registered thresholds between calculations; a
   reader should not take it as experimental confirmation. The page says so.

## Reproduce

From the topic directory, virtualenv active, ngspice 42 on PATH,
`AIPE_DEVICES_DATA` set (or the fallback file present):

    python review/sim/run_grid.py                 # grid, time-step study, sanity (5 min)
    python review/check/closed_form.py            # criteria A, B1, B2, plane shares, loss formula (10 s)
    python review/check/boundaries.py             # boundaries from the circuit (10 min)
    python review/check/plane_c.py                # coarse plane share for C
    python review/check/mechanism.py              # waveform timings, loss balance, anchor run, 450 V near 10 kW (4 min)
    python review/check/level2_summary.py <level2-circuit-spec.yaml of AIPE-Workflows examples/dab-10kw>
    python review/check/compare_builder.py        # reads the builder's result files

One coarse scan point (400 V, 300 ns, 0°) did not meet the steady-state
criterion; it lies far from any bracket and enters no number above.
