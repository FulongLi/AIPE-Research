# Design note: 003 Voltage from Earth's rotation through its own field

Step 1, for criticism. Not a pre-registration. Numbers marked (est.) are hand
estimates made while planning; none may be quoted as a result.

## Question

A MnZn ferrite shell at rest in a laboratory is reported to give a steady
17.3 ± 1.5 µV and 25.4 ± 1.5 nA that reverse when it is turned by 180° [1].

- **Q1, theory.** What steady voltage and current does Maxwell's theory with
  Ohm's law give for this shell and its meter circuit, all moving together?
- **Q2, experiment.** Which unnoticed errors could give the published pattern,
  how large must they be, and what do the open data exclude?

The two are answered separately. A zero in Q1 does not identify the error in
Q2, and no software result shows whether the effect exists.

## What planning turned up

1. **The disputed step can be tested, not only argued.** The refutation [2]
   says the time derivative was dropped in the inertial frame. We give the
   *material* a velocity v_m and the *magnetic geometry* a velocity v_g. The
   device has v_g = v_m; the steady equation of [1] is that of v_g = 0, material
   streaming through a fixed shape, which is a real generator. One solver covers
   both, so the second case is the positive control.
2. **We expect zero for Q1, and say so.** At rest with the device, steady fields
   give curl E' = 0, and a closed ohmic circuit then carries no current, for any
   permeability. The calculation tests this argument and must be able to
   contradict it.
3. **Eq. (25) may not follow from its own equation.** With the time derivative
   dropped, shell and leads see different v·B: about 14 mV against 4 mV over
   27.9 cm (est.), so a consistent closed loop should give millivolts, not
   microvolts. To be computed.
4. **The prediction is not independent of the measurement.** Its conductivity
   (2.07 S/m) comes from the same voltage and current. With the approximate
   data-sheet value the paper quotes (5 S/m), eq. (25) gives about −54 µV (est.).
5. **Orientation is confounded with height.** The table is perpendicular to a
   field dipping 57.5°, so at 0° and 180° the axis is inclined 32.5° and one
   clip is 15 cm higher (est.); at 90° and 270° the axis is level. A vertical
   temperature gradient has the reported symmetry. The authors correct for
   temperature, so only the *error* of that correction matters: 0.041 K. A
   probe that read air instead of ferrite would err by 0.02 to 0.12 K (est.)
   and, with warm air above, with the reported sign.
6. **Against point 5:** the solid cylinder should show the same error, about
   1.3 times larger (est.), and is
   reported to show none. The idea survives only if its
   separate probe pair was coupled much better. The clip angles (145° and 35°)
   alone fail: their height difference does not change under the 180° turn.

## What counts as which outcome

Thresholds are proposals for the pre-registration.

| | Outcome | Criterion |
| --- | --- | --- |
| Q1 | claim supported | both routes give a converged steady emf with the sign of eq. (25) and 50 to 150 % of its size |
| Q1 | claim refuted | both routes below 0.14 µV (1 % of eq. (25)), and the positive control within 1 % of its closed form |
| Q1 | inconclusive | routes disagree, control fails, or any other value (reported as found) |
| Q2 | mechanism sufficient | inside parameter ranges fixed beforehand it gives the odd 0°/180° offset *and* the nulls at 90°/270° and in the solid cylinder |
| Q2 | mechanism excluded | nowhere in those ranges does it do so |
| Q2 | undetermined | the deciding parameter is not published; we name it |

If no mechanism is sufficient, the page says so as prominently as a zero in Q1.

## Method

**Anchor.** Reproduce eq. (25) and its uncertainty: −13.7 ± 7.2 µV published,
−13.6 µV and a 16 to 84 % range of −21 to −7 µV in the estimate.

**Q1, two routes without shared code or parameter file.** Both take the inputs
from the paper. Cross-section problem with return lead and load as a circuit
constraint; start-up transient (time constant about 2.5 µs, est.) and steady
state; full (v_m, v_g) plane.

| | Route A | Route B |
| --- | --- | --- |
| Who | builder (this session) | checker, fresh context, given the problem statement and not route A's result |
| How | harmonic and Bessel series, rest frame and inertial frame | finite elements, inertial frame, shell moving through the mesh |
| Tools | Python 3.13, NumPy 2.6.0, SciPy 1.18.1, mpmath 1.3.0 | NGSolve 6.2.2608 |

Controls: static shell field (closed form); sliding bar, v·B·l; v_g = 0. Halving
mesh and time step must change the emf by less than 0.05 µV. The inertial frame
cancels terms of 4 to 14 mV, so route B needs about
1 part in 10⁵, its hard part. Finite length: the general argument plus one coarse
3-D case.

**Q2, data.** Errors-in-both-variables fit of voltage and current against
temperature difference, per orientation. Offsets split into a part that reverses
with the shell and one that does not; common or free slopes. The ratio of
voltage to current slope gives a second value of the resistance. 

The five files hold only the plotted points: per orientation 16 to 31 bins of
temperature difference, mean voltage or current, and error. Missing are the
number of readings per bin, run labels, dates, the two single temperatures,
which runs used ice, and the mu-metal and cage runs. So they can give offsets,
slopes and their scatter between bins. They cannot give run-to-run scatter,
drift, the standard error of a bin, or a test against absolute temperature or
ice; any confidence interval from them is conditional on bins being independent.

**Q2, error budget.** Each mechanism gets a size, a symmetry under the turn, and
a verdict against every published control: probe coupling with a thermal model of
shell, air, tape and leads; clip and probe position; meter and probe offsets;
ammeter burden and contact resistance; Nernst voltage; magnetic drift; daily
field change; rectified pick-up. The nulls in mu-metal
(small Seebeck coefficient) and in the aluminium cage (which also evens out
temperature) may not separate the hypotheses at all; we check.

## Hardware stage, cheapest first

1. **Tilt test with the same device.** Keep the axis in the north-south vertical
   plane and change its inclination. Between +32.5°, 0° and −32.5° the claim
   goes as 1 : 0.84 : 0.42 with one sign, a vertical-gradient error as
   1 : 0 : −1 (est.). Needs about 2 µV, which the published set-up reached.
2. **Swap the probe pairs** of shell and solid cylinder; repeat isothermally in
   a stirred, non-conducting bath.
3. **Electric drive.** By the claim's own account the driver in the laboratory is
   the field v × B, 16 mV/m. Apply such a field with plates, reverse it slowly
   and detect in step, which removes thermal drift.
4. **Scaling** with length, wall and a coil field, where the claim gives a unique
   prediction; where it does not, the row is dropped.

**Power.** Matched load at the published values: V²/4R ≈ 0.11 pW (est.). The
page adds a bound per volume if eq. (25) held up to magnetic Reynolds number 1.

## Inputs and rights

- [1] Phys. Rev. Research 7, 013285 (2025), doi 10.1103/PhysRevResearch.7.013285,
  arXiv 2503.15790, CC BY 4.0: read.
- Data: doi 10.5281/zenodo.14676436, CC BY 4.0, dataset_Fig3 to Fig7.xlsx,
  downloaded; MD5 sums match the record, SHA-256 goes into `data/README.md`.
  A script printed headers and cell counts only; **no measured value is looked at
  before the pre-registration is committed**. One gap to settle there: Fig. 5 at
  270° has 43 temperature differences but 31 currents. The offsets published in
  the paper are known to us, so the refit is not blind.
- [2] arXiv 1712.04283 and arXiv 2510.00066: read.
- Phys. Rev. Research 8, 028001 and 028002 (2026): **not read**, the publisher
  shows a browser check. Nor have we read the 2016 theory paper or the 2018 null
  experiment, known only through [1] and [2].
- Ferrite thermal properties and heat-transfer ranges: open sources to be found.

## Compute, risks, time box

- **Compute:** 4 cores, 15 GB, no GPU; minutes per case expected, untested.
- **Risks:** a trivial zero (hence the control and point 3); cancellation error;
  a thermal model with enough freedom to fit anything (hence fixed ranges and the
  solid cylinder as a joint condition); the unread comment and reply may already
  answer Q1, in which case Q1 becomes a check and Q2 the contribution.
- **Time box:** 4 million tokens, report at 2. Route B gets two attempts at the
  moving mesh; then Q1 rests on route A and a rest-frame finite-element run and
  is labelled weaker.

## Three figures

1. Emf against v_g/v_m: device, positive control, eq. (25) and the measured value.
2. Refitted offsets by orientation, shell and solid cylinder, with uncertainties.
3. Size of each error mechanism against the 17.3 µV needed, marked by whether it
   has the right symmetry and survives the controls.
