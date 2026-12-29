# Pre-registration: 003 Voltage from Earth's rotation through its own field

Committed before the first result. Later changes go under "Deviations" with a
date; the text above them is not rewritten. Reasons and references [1] to [4]
are in `DESIGN.md` (commit `0579133`).

## What was known when this was written

- The paper's text and published numbers, so the refit of its data is not blind:
  17.3 ± 1.5 µV, 25.4 ± 1.5 nA, 18.2 µV and 419 µV/K at 180°, 417 µV/K for the
  solid cylinder, zero reported at 90°, 270°, for the solid cylinder and mu-metal.
- The headers and cell counts of the five data files. **No measured value has been
  looked at.**
- Eq. (25), reproduced: −13.6 ± 7.0 µV (`results/anchor_eq25.json`).
- A discarded finite-element trial at μ_r = 1, for speed and round-off only.
- Hand estimates in `design/`. We expect Q1 to give zero, for the reason given there.

## Questions

- **Q1.** What steady voltage and current does Maxwell's theory with Ohm's law
  give for the shell and its meter circuit, all moving together?
- **Q2.** Which unnoticed errors could give the published pattern, how large must
  they be, and what do the open data exclude?

A zero in Q1 does not name the error in Q2. No result here shows whether the
effect exists. Q1 is a proof with a numerical illustration: the proof is written
out separately, one page, with the assumption behind each step.

## Q1: definition

**Inputs, from [1].** μ_r 9500, σ 2.07 S/m, outer radius b 10 mm, radius ratio
0.61, length between clips 0.279 m, B∞ 45 µT along x, v 354 m/s along y.

**Our choices.** Cross-section problem. Return lead: round, radius 1 mm, centre at
x = −20 mm, y = 0, non-magnetic, σ 10⁵ S/m (chosen so that its own eddy currents
die quickly; its resistance is about 0.1 % of the shell's and is counted). Meter:
open, short, and 683 Ω.

**Velocities.** The material has velocity v_m, the magnetic geometry v_g. Device:
v_g = v_m. Steady equation of [1]: v_g = 0. Values between are for the figure.

**Rules for both routes.**

- The current density J is an unknown. Neither J = 0 nor a steady state is put in.
- The start field is not the static one. Two starts: the undisturbed field B∞
  everywhere, and zero field in the conductors. The end must not depend on it.
- Run to at least 50 µs. In the wall, report −∂B/∂t, ∇ × (v × B) and the
  diffusion term separately over time (root mean square and maximum).
- Report the volume average of J/σ times length (the emf as [1] and [4] define
  it), the open-circuit voltage, the current into 0 and 683 Ω, and the map of axial
  current in the open circuit. The paper does not say for which circuit its
  average is meant; read for the open circuit in which it was compared, it is
  zero by conservation of charge.
- Solve also the shell at rest in a uniform applied field v × B, and compare.

**Route A**, builder: harmonic and Bessel series, NumPy and SciPy. **Route B**,
checker in a fresh context: NGSolve finite elements in the inertial frame. The
checker gets `review/PROBLEM.md` and nothing else of this topic until its numbers
are delivered. No code or parameter file is shared.

**Controls, before the device.**

| Control | Target | Tolerance |
| --- | --- | --- |
| Static field in the wall, mean of B_x | closed form, 143.3 µT | 0.1 % |
| v_g = 0, shell and lead, σ divided by 1000, open circuit | v·l·(mean B_x wall − mean B_x lead) from the closed-form static field, 8.60 mV | 1 % |
| v_g = 0 at the full σ | route A against route B | 1 % |
| **Numerical floor:** solid cylinder, μ_r 9500, v_g = v_m | zero, on which both sides agree | below 0.14 µV |
| Half mesh and half time step | same emf | 0.05 µV |

One coarse 3-D case of finite length is computed as an illustration; it carries no
verdict.

**Outcomes.**

- **Claim supported:** both routes give a converged steady emf, as volume average
  or through the closed circuit, with the sign of eq. (25) and 50 to 150 % of it.
- **Claim refuted:** both routes below 0.14 µV (1 % of eq. (25)) for the volume
  average and for the closed circuit, each route's floor below 0.14 µV, and all
  controls met. "Refuted" refers to the derivation from Maxwell's theory with
  Ohm's law, not to the measurement.
- **Inconclusive:** routes disagree, a floor or control fails, or any other value,
  which is reported as found.

Separately reported, without a verdict on the device: whether eq. (25) follows
from its own equation, by comparing it with the v_g = 0 solution.

If route B fails twice on the moving mesh, Q1 rests on route A and a finite-element
run in the rest frame, and is labelled weaker.

## Q2, part 1: the open data

Source: doi 10.5281/zenodo.14676436, CC BY 4.0, Fig. 3 to 7.

**Which rows.** A bin counts if temperature difference, reading and error are all
present in its row. At 270° in the Fig. 5 file 43 temperature differences stand
beside 31 currents; the rest are dropped and counted. No other exclusion.

**Primary fit,** per data set: errors-in-both-variables straight lines with one
common slope and one offset per orientation; reading errors as listed, 0.005 K for
the temperature difference. Derived: reversing part o = (V180 − V0)/2, constant
part c = (V180 + V0)/2, and the offsets at 90° and 270°. The current is treated alike.

**Uncertainty.** Three estimates: from the listed errors; scaled by the residuals;
bootstrap, 10,000 samples, in blocks of three neighbouring bins, seed 3. The
**widest** counts. All assume that bins are independent beyond a block; readings
per bin and runs are not published.

**Secondary:** free slopes per orientation; ordinary least squares, the paper's
method; ratio of voltage to current slope as a second value of the resistance.

**Statements.** An offset is *present* if its 95 % interval excludes zero, *shown to
be small* if the interval lies within ±3 µV, otherwise *undetermined*. The published
o is *reproduced* if ours lies within ±3 µV of 17.3 µV.

## Q2, part 2: the mill

Each mechanism is drawn 100,000 times (more if fewer than 20 draws hit) from its
prior ranges, seed 3, and must meet **all** conditions at once, for the shell and
for a solid cylinder computed with the same draw:

| | Condition | Tolerance |
| --- | --- | --- |
| C1 | reversing part o = +17.3 µV, negative at 0° | ±3.0 µV, twice the published uncertainty |
| C2 | constant part c = 0 | ±3.0 µV |
| C3 | offsets at 90° and 270° zero | ±3.0 µV each |
| C4 | solid cylinder: o, c, 90°, 270° zero | ±3.0 µV each |
| C5 | slopes of shell and solid equal | ±3 % |
| C6 | spread of the offset between runs no larger than the scatter of the bins about the fitted line, from part 1 | that scatter |

The paper gives no uncertainty for its zeros or slopes; C2 to C5 are our choice.
Seebeck coefficients of the two pieces are drawn with 5 % spread each, for every
entry. C4 is applied with clip coupling equal on both pieces and with it free.

**Reference and verdict.** The reference is a mechanism with exactly the published
symmetry and only its size unknown, even over ±100 µV; f0 is its fraction under the
same conditions (about 0.01, from C1 and C5). Each mechanism is judged by its
fraction f over f0:

- **sufficient:** f/f0 of 0.3 or more;
- **possible:** 0.01 to 0.3;
- **excluded:** below 0.01;
- **undetermined:** the verdict changes when all ranges are halved or doubled
  about their centre (bounded quantities stay within their bounds), or between the
  two readings of C4.

Eq. (25), with the published spread of its inputs, goes through the same mill and
is listed beside the others. Its conductivity was derived from the measured signal,
so it is also run with 5 S/m ± 50 %.

**These fractions depend on the ranges.** They measure how special the needed
conditions are, not how probable a mechanism is. For every mechanism that is not
excluded the page prints what it needs, in words and numbers.

**Mechanisms and ranges.** *P*: published in [1]. *J*: our judgement, no source found.

| | Mechanism | Ranges |
| --- | --- | --- |
| M1 | Probe reads partly air | probe share 0 to 0.3 (J) |
| M2 | Clip contact sits partly at air temperature | clip share 0 to 0.6 (J) |
| M3 | M1 and M2 together | as above |
| M4 | M3 with draught through the bore | exchange 0 to 3 mW/K along the bore at 0° and 180° (J) |
| M5 | Constant offsets of meter and probe pair | ±1 µV; ±0.02 K (P, widened) |
| M6 | Clip and probe positions round the shell | angles ±10° (J) |
| M7 | Seebeck coefficient depending on magnetisation | up to ±5 % (J) |
| M8 | Nernst type | up to ±10 µV/K at saturation, 0.4 to 0.5 T (J) |
| M9 | Seebeck coefficient uneven along the shell | even and odd part up to ±10 % each (J) |
| M10 | Flux change: magnetic drift, daily field variation | whole wall flux in 1 h to 10 h; ±100 nT per day (J) |
| M11 | Rectified pick-up | bounds of [1], ±0.2 µV (P) |

**Thermal model** for M1 to M4 and M9: transient, one dimension along the piece,
with clip and probe nodes; 8 h run, first hour dropped as in [1]; offset by the
regression of part 1. Surroundings: vertical gradient 0.6 to 2 K/m, warm above (P);
horizontal gradients ±1 K/m north-south and east-west (P, taken as bounds); daily
drift up to ±0.2 K/h of the mean and ±0.1 K/m per hour of the gradient (J); in half
of the runs an ice step that scans the axis difference over ±0.15 K (P for the range).
Ferrite conductivity 3 to 6 W/mK, heat capacity 3.3 to 3.9 MJ/m³K, surface
coefficient 5 to 12 W/m²K with radiation (J). Time step and cell size are halved
once; the offset must change by less than 0.3 µV. If a source for a J range is found
before the mill runs, it replaces the range by a dated entry.

If no mechanism is sufficient or possible, the page says so as prominently as a
zero in Q1.

**Controls table.** For each published control the page states whether it separates
the claim from each mechanism, taken from the mill: a control separates if removing
its condition changes f by more than a factor of 2.

## Baseline and tuning

No method competes for accuracy. Eq. (25) and the error mechanisms pass the same
conditions, tolerances, seeds and number of draws; none is tuned.

## What would change the conclusion

- Q1: a steady diffusion term that survives in either route.
- Q2: single-run data with times; measured clip and probe coupling; row 1a of the
  hardware stage, the shell inclined in the east-west plane.

## Limits

Linear, homogeneous ferrite without hysteresis; Ohm's law; first order in v/c;
Earth's rotation taken as uniform motion in the calculation (the proof covers
rotation). Time box 4 million tokens, report at 2.

## Deviations

- **2026-12-29, route A.** Across the wall the series uses Legendre polynomials
  instead of Bessel functions, because the transient with a moving far field is
  then one matrix problem. Bore and outside remain exact harmonic series. Bessel
  functions serve as a separate check of the decay rates. Written after the
  controls and before the device was run.
- **2026-12-29, addition.** The comparison of eq. (25) with its own equation is
  also made at other permeabilities with the Reynolds number kept. Added after
  the first run of route A. It carries no verdict on the device.
- **2026-12-29, additions after review.** Written before the data were opened and
  before the mill was run, but **after the first run of route A, which gave zero
  for the device**. Route B was not finished.
  - *If the refitted reversing part differs from 17.3 µV by more than its own 95 %
    interval,* the mill is run for both values and both are shown.
  - *The claim in the mill.* Eq. (25) passes at about 9 f0. The mill asks whether a
    mechanism fits the published pattern; the claim was made for that pattern and
    its conductivity was taken from the signal. Passing says nothing about whether
    the claim is possible. That is Q1.
  - *A further Q1 outcome:* **non-zero, but not eq. (25)**, if both routes agree on a
    converged emf above 0.14 µV that lies outside 50 to 150 % of eq. (25) or has the
    other sign. It would refute eq. (25) and leave an effect. Until now such a value
    fell under "inconclusive".
  - *A control near the threshold:* geometry and material slipping by 10⁻³, 10⁻⁴ and
    10⁻⁵ of v; the voltage must be that share of the 8.60 mV within 1 %, so that a
    signal below 0.14 µV is shown to be visible.
  - *Known and unknown tests.* C1 to C5 use published values we already know. Passing
    or failing them is an account of the publication, not a prediction. Only C6 and
    the refit use something not yet seen. The page says so.
  - *Whole plane.* Beside the fractions, the page shows the needed offset as a line in
    the plane of coupling share and following fraction.
  - *Leave one out.* The refit also gives the range of each offset when any one bin is
    left out, and its shift for a shared temperature error of 0.0065 K. No
    significance is quoted.
- **2026-12-29, the four conclusions,** worded before Q2 is run:
  1. *Q1 zero, no mechanism sufficient:* "The published voltage is unexplained:
     standard theory gives none, and none of the errors we could think of reproduces
     the pattern within the ranges we judged plausible."
  2. *Q1 zero, a mechanism sufficient:* "Standard theory gives no voltage, and [the
     mechanism] can reproduce the published pattern within the ranges we judged
     plausible. Whether it did is open; only a measurement can tell."
  3. *Q1 supports the claim, no mechanism sufficient:* "Standard theory gives a
     voltage of the published size, and none of the errors we could think of
     reproduces the pattern. The published reading stands and needs an independent
     repetition."
  4. *Q1 supports the claim, a mechanism sufficient:* "Standard theory gives a voltage
     of the published size, but [the mechanism] can reproduce the pattern as well.
     The published measurement does not separate the two."

  "Possible" mechanisms are named after the sentence with what they need. If Q1 is
  inconclusive, or non-zero but not eq. (25), the first half of the sentence says so.
- **2026-12-29, the 270° current series is left out.** Written after the data were
  opened and before any fit. In the deposited file for Fig. 5 all 31 currents and
  errors at 270° equal those at 90° digit for digit (`results/q2_duplicates.json`);
  no other two series agree like this. The published figure shows two different
  series, and the 270° one reaches 0.21 K, as do the 43 temperature differences in
  the file. This looks like a copying slip in the deposited file and does not touch
  the figure. The current at 270° can therefore not be refitted. Nobody was
  contacted.
- **2026-12-29, after the refit and before the mill was written or run.**
  - *What the refit showed against the conditions* (`results/q2_refit.json`). The
    slope of the shell is 0.88 of the solid's (95 % interval 0.79 to 0.98), not equal
    within 1 %; the 1 % held only for the 180° series. The solid cylinder is not at
    zero at 90° and 270°: −6.5 and −9.0 µV, both intervals exclude zero.
  - *Two sets of conditions.* **Set A** is the registered one, C1 to C6, and gives the
    verdict. **Set B** follows the deposited data: C1 16.7 ± 3 µV; C2 and C3 as before;
    C4 reversing part ±3.5 µV and the other solid offsets ±10 µV; C5 slope ratio 0.79
    to 0.98; C6 as before. Set B is shown beside set A, each with its own f0.
  - *Scatter for C6:* 4.3 µV, the standard deviation of the bins about the fit.
  - *Thermal model.* The rod with side exchange is solved exactly in cosine modes and
    in time, so doubling the number of modes replaces halving cells and steps. Clip
    and probe have no heat capacity. Three runs per orientation, 15 times from 1 to
    8 h; points beyond ±0.15 K are dropped, as in the published figure. In every run a
    scan takes the probe difference from one value to another within ±0.15 K, with a
    time constant of 0.5 to 5 h (J), on top of the standing gradients; these vary by
    ±30 % between runs (J).
  - *One parameter added,* because it decides the sign k1 − k2: a share of 0 to 0.6 of
    the scan reaches the ferrite by radiation, past the air (J).
  - The two clips are drawn separately; their difference acts through the lag
    of the ferrite behind the mean air temperature.
  - *Draught* counts as extra conductance along the shell at 0° and 180°.
  - *"Coupling equal or free"* (C4) covers clip and probe shares alike.
  - *Thermal ranges stay J.* A search summary names 3.5 to 4.3 W/mK and about
    1050 J/kgK for MnZn ferrite, inside the ranges, but the pages could not be opened
    from here, so they are not cited.
- **2026-12-29, two additions while the full mill was running;** a trial with 10,000
  draws had been seen, no output of the full run.
  - *Longer blocks.* Neighbouring residuals are correlated at 0.6 to 0.8, so the block
    bootstrap is repeated with blocks of six and nine bins. The widest interval of
    all is quoted.
  - *M12, uneven Seebeck coefficient with a local warm or cold spot.* The thermal
    model of M9 has only surroundings that vary linearly along the shell. M12 adds a
    spot fixed in the room: Gaussian, ±0.3 K in the air (J), centre anywhere along the
    shell at 0°, width 3 to 10 cm (J), steady; it is met mirrored at 180° and not at
    all at 90° and 270°. Unevenness as in M9, drawn separately for each piece. It is
    judged like the others.
- **2026-12-29, after both results: wording of the conclusion.** The four sentences
  above did not foresee the outcome "undetermined", which two mechanisms have; one of
  them passes at the base ranges when the probe coupling may differ between the two
  pieces. Sentence 1 as written would claim too much. It stays above unchanged; the
  page uses: "Standard theory gives no voltage, so the published one is unexplained.
  Of twelve errors we tested, ten cannot give its pattern in the ranges assumed; two
  remain open."
