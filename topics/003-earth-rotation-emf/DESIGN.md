# Design note: 003 Voltage from Earth's rotation through its own field

Step 1, fourth version, after the report from topic 005. Not a pre-registration. Numbers marked (est.) are
planning estimates, most from `design/estimate.py`; none may be quoted as a result.

## Question

A MnZn ferrite shell at rest in a laboratory is reported to give a steady
17.3 ± 1.5 µV and 25.4 ± 1.5 nA that reverse when it is turned by 180° [1].

- **Q1, theory.** What steady voltage and current does Maxwell's theory with
  Ohm's law give for this shell and its meter circuit, all moving together?
- **Q2, experiment.** Which unnoticed errors could give the published pattern,
  how large must they be, and what do the open data exclude?

The two are answered separately. A zero in Q1 does not identify the error in
Q2, and no software result shows whether the effect exists.

**Where the dispute stands.** That the emf is zero was argued in 2017 [2] and
again in the 2026 comment [3]: the shell's own field moves with the shell, and
what remains is curl-free. The authors reply [4] that in a shell of low magnetic
Reynolds number the field also *diffuses* relative to the body, so the current
need not vanish; they agree on zero for a solid cylinder and for high Reynolds
number. A zero here is therefore not our discovery. Ours is a calculation that
**contains the diffusion and does not assume the current either way**, together
with what the open data exclude and tests that can decide.

## What planning turned up

1. **The disputed step can be tested, not only argued.** The refutation [2]
   says the time derivative was dropped in the inertial frame. We give the
   *material* a velocity v_m and the *magnetic geometry* a velocity v_g. The
   device has v_g = v_m; the steady equation of [1] is that of v_g = 0, material
   streaming through a fixed shape, which is a real generator. One solver covers
   both, so the second case is the positive control.
2. **We expect zero for Q1, and say so.** It is a proof with a numerical illustration. At rest with the device, steady fields
   give curl E' = 0, and a closed ohmic circuit then carries no current, for any
   permeability. The calculation can test the codes, whether the
   transient really settles to that state, and point 3; it cannot overturn
   Maxwell's equations, only show what follows from them. The same argument makes the device in Earth's motion and the
   device at rest in an applied uniform field E' = v × B one and the same problem.
   The authors expect no voltage in the second case, with charged plates [4]. If
   both routes return one solution for both cases, that states the disagreement
   more plainly than any formula.
3. **Eq. (25) may not follow from its own equation.** With the time derivative
   dropped, shell and leads see different v·B: about 14 mV against 4 mV over
   27.9 cm (est.), so a consistent closed loop should give millivolts, not
   microvolts. To be computed.
   Also, the published emf is an average of J/σ over the wall. The paper does not
   say for which circuit the average is meant; read for the open circuit in which
   it was compared, it is zero by conservation of charge. We have not found this
   objection in [2] or, on the planning session's reading, in [3] or [4]. Currents
   may still circulate inside the wall, so their distribution is shown with the sum.
4. **The prediction is not independent of the measurement.** Its conductivity
   (2.07 S/m) comes from the same voltage and current. With the approximate
   data-sheet value the paper quotes (5 S/m), eq. (25) gives about −54 µV (est.).
5. **Orientation is confounded with height and with north and south.** The table
   is perpendicular to a field dipping 57.5°, so at 0° and 180° the axis is
   inclined 32.5° and one clip is 15 cm higher (est.); at 90° and 270° it is
   level. A vertical temperature gradient has the reported symmetry, and so has a
   horizontal north-south one if there is no east-west part. The authors correct
   for temperature, so only the *error* of that correction matters: 0.041 K.
6. **That lead is weaker than first written, and has two parts.** The probe reads
   a share e_p of the air's temperature and 1 − e_p of the ferrite's. The voltage
   is made at the clip contacts, which sit at a share e_c. If ferrite and air
   differences stay in proportion, both change only the slope and give **no
   offset**. An offset needs two gradients: a standing one, which the ferrite
   follows by a fraction k1, and the one that scans the axis (ice, walls, drift),
   followed by k2. It goes as **(e_p − e_c)·(k1 − k2)**. With k2 = 1, k1 = 0.60 to
   0.76 and 2 K/m, 17 µV needs a difference of 0.35 to 0.58; at 0.6 K/m none
   suffices (est.). A taped probe should have only a few per cent; a clip touching
   at one spot could have 0.27 to 0.56 (est.). Tests, fixed beforehand:
   - *Sign.* The paper puts the positive clip and DVM1 at the north end, the upper
     one at 0°, and its voltage rises with temperature difference. With warm air
     above and k1 < k2, a probe error gives the reported signs (negative at 0°) and
     a **clip error the opposite**. The likelier error thus needs k1 > k2.
   - *Slope.* The published slopes agree within about 1 % (419 and 417 µV/K). For
     such a difference k2 must lie within 2 to 3 % of 1 (est.), unless both slopes
     are distorted alike. Shell and solid are separate pieces, so the test carries
     a spread of the Seebeck coefficient between pieces.
   - *Solid cylinder.* The same shares would give about 1.25 times the offset
     (est.); zero is reported. But it is not an equal control: on the shell one
     clip jaw sits in the bore, and a solid rod has none.
   - *Scatter.* The offset follows the standing gradient, reported between 0.6 and
     2 K/m, so it should vary between runs, and at the second site.

   *Time matters.* Ferrite and air equalise in about 20 min, the shell along its
   axis in 2.3 h (est.), and runs of 5 to 10 h began in the morning. k1 and k2
   are only the steady limit of a transient model. *Draught:* the bore is an open
   tube, inclined only at 0° and 180° and absent in the solid. *Already excluded*
   on the published numbers: a mere slope error, which would have to be 27 % or
   more at temperature differences up to 0.15 K, unless it affects every
   orientation and both pieces alike. The clip angles (145° and 35°) alone fail
   too: their height difference does not change under the turn.
7. **Thermovoltages that depend on the material's state**, raised in [3]:
   - *Seebeck coefficient depending on magnetisation:* the voltage is still
     proportional to the temperature difference, so a slope and no offset.
   - *Nernst type* (magnetisation times transverse gradient): this **does reverse**
     at 180°, but at 1 K/m needs 62 µV/K in a wall at 143 µT. Scaled to a
     saturation near 0.4 T that is 0.17 V/K, which looks far too large. The
     solid cylinder would keep 0.63 of it, and 90° and 270° need not be zero (est.).
   - *Seebeck coefficient uneven along the shell:* with equal end temperatures
     it gives an offset that reverses at 180° only if the coefficient is uneven
     *symmetrically* about the middle and one half of the shell is warmer, the
     other colder (`design/symmetry.py`). At ±0.1 K the middle must differ by
     about 90 µV/K (est.). The solid cylinder is another piece and need not show it.

## What counts as which outcome

Q1 as accepted by the planning session, plus its fixed control; the Q2 rule is new and
needs a decision.

| | Outcome | Criterion |
| --- | --- | --- |
| Q1 | claim supported | both routes give a converged steady emf, as volume average or through the closed circuit, with the sign of eq. (25) and 50 to 150 % of its size |
| Q1 | claim refuted | both routes below 0.14 µV (1 % of eq. (25)) for the volume average and for the closed circuit, each route's numerical floor also below 0.14 µV, and the positive control within 1 % of its closed form |
| Q1 | inconclusive | routes disagree, floor or control fails, or any other value (reported as found) |
| Q2 | mechanism sufficient | at least 10 % of 100,000 draws from priors fixed beforehand meet **all** published conditions at once: offset at 0°/180°, nulls at 90°/270° and in the solid, equal slopes, scatter |
| Q2 | mechanism possible | 0.1 to 10 % of draws; we name the unpublished parameter that decides |
| Q2 | mechanism excluded | below 0.1 % of draws, also with all prior ranges doubled |

The Q2 fractions measure how special the needed conditions are, not a probability
that the mechanism acted. They are repeated with prior ranges halved and doubled;
if the verdict changes, it is "possible". The solid's null is applied once with
equal and once with free clip coupling.

If no mechanism is sufficient, the page says so as prominently as a zero in Q1.

## Method

**Anchor, done.** `src/anchor_eq25.py` gives −13.6 ± 7.0 µV against the published
−13.7 ± 7.2 µV; averaging the full field, eq. (18), gives the same −13.6 µV
(`results/anchor_eq25.json`).

**Q1, two routes without shared code or parameter file.** Both take the inputs
from the paper. Cross-section problem with return lead and load as a circuit
constraint; start-up transient (time constant about 2.5 µs, est.) and steady
state; full (v_m, v_g) plane.

- The current J is an unknown, never set. The start field is **not** the static
  one, so that there is something to diffuse.
- Inside the wall the terms −∂B/∂t, ∇ × (v × B) and η∇²B are reported separately
  over time. The claim needs the last one to stay non-zero after many diffusion
  times.
- Reported side by side: the authors' volume average, and voltage and current of
  the meter circuit, open and shorted, and the map of axial current over the wall.
- Each route also solves the shell at rest in a uniform applied field v × B.

| | Route A | Route B |
| --- | --- | --- |
| Who | builder (this session) | checker, fresh context, given the problem statement and not route A's result |
| How | harmonic and Bessel series, rest frame and inertial frame | finite elements, inertial frame, mesh region carried along with the shell |
| Tools | Python 3.13, NumPy 2.6.0, SciPy 1.18.1, mpmath 1.3.0 | NGSolve 6.2.2608 |

Controls: static shell field (closed form); sliding bar, v·B·l; and v_g = 0, whose
open-circuit voltage at small Reynolds number is v·l times the difference of the
static mean fields of shell wall and return lead, both closed forms with the lead's
place fixed beforehand. The 1 % is tested there, then followed up to 0.088. Halving
mesh and time step must change the emf by less than 0.05 µV. Finite length: the
general argument plus one coarse 3-D case.

*Floor.* A discarded trial of route B at μ_r = 1 ran at 0.2 to 0.7 s per step and
left 10⁻⁹ µV beside terms of 4.4 mV. That floor says little: the field there is
linear and represented exactly. The floor that counts is the **solid cylinder at
μ_r = 9500**, for which both sides predict zero; it is measured after the
pre-registration. The trial also showed that averaging over the exact instead
of the meshed area fakes 0.17 µV, more than the threshold.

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

The scatter of the points about each line is compared with what test 4 of point 6
demands; averaging over runs inside a bin weakens this test, and we say by how much.

**Q2, error budget.** Each mechanism gets a size, its symmetry under the turn, and
a verdict against every published control. Mechanisms: probe and clip
coupling, from a transient model along the shell with clip and probe nodes, driven
by standing vertical and horizontal gradients, a daily drift and an ice step;
draught through the bore; clip and probe position; meter and probe
offsets; ammeter burden and contact resistance; the three thermovoltages of
point 7; magnetic drift;
daily field change; rectified pick-up. The controls get a table of their own:

| Control | Does it separate the claim from a temperature error? (expected) |
| --- | --- |
| 90° and 270° | no: axis level and east-west, both predict zero |
| Solid cylinder | partly: other clip seating, no bore, another piece and another probe pair |
| Mu-metal shell | no: a Seebeck coefficient of a few µV/K hides a temperature error, and it says nothing about a property of the ferrite [3] |
| Aluminium cage | no: it also evens out temperature |
| Second site | partly: other gradients should give another offset |

## Hardware stage, cheapest first

A voltmeter resolving 0.1 µV and good to about 1 µV over hours, as published, is
enough for all rows; the shell is about 700 Ω. Rows 1, 2 and 4 use one shell of
the published size (length 30 cm, outer diameter 20 mm, bore 12 mm).

| | Test | Claim, eq. (25) | Temperature error |
| --- | --- | --- | --- |
| 1a | **East-west tilt.** Axis in the east-west vertical plane, inclined 32.5° | **−1.4 µV** | vertical part in full, about 17 µV |
| 1b | **Level north-south axis** | **−11.5 µV** | vertical part gone; horizontal part stays |
| 1c | North-south axis at −32.5° | −5.8 µV, same sign | vertical part reversed |
| 2 | **Even temperature.** Shell in a stirred, non-conducting liquid bath in a plastic tank; then the gradient reversed on purpose | unchanged | vanishes, then changes sign |
| 3 | **Thinner wall.** Same outer size, bore 16 mm, then 18 mm | −39, then −92 µV | shrinks to about 0.8, then 0.55 of its value |
| 4 | **Seebeck scan.** Both ends at one temperature, a small heater collar (about 1 K) moved along the shell in steps | no change with collar position | maps the unevenness of point 7 |
| 5 | **Length**, 30 and 20 cm of the same tube | in proportion to length | depends on the ends; to be computed |

All values are for the published inputs (est.). In every run the ambient gradient
is measured along and across the shell with separate sensors, and probe pairs are
swapped between pieces. Rows 1a and 1b together decide between
the claim and a vertical gradient; one run per position has the gradient reversed
on purpose, which also exposes a horizontal one. **In all rows** the temperature is
measured at the clip contact itself, with the voltage wire as one leg of a
thermocouple, and every position is run with the bore open and plugged with a
non-conductor. The claim does not depend on the plug.
Row 3 is the authors' own recommendation [4], and here the two explanations move
in opposite directions. Its walls are 2 mm and 1 mm. We expect the first to be
workable and the second to be fragile in sintered ferrite; that is judgement, and
whether such tubes can be bought is not checked. The authors are sceptical of rings
joined end to end [4]. The wall is varied on one tube by widening its
bore, so that conductivity and Seebeck coefficient stay those of one batch.

*Not a test of point 7:* turning only the shell end for end in the clips. The
harmful, symmetric unevenness gives the same voltage after the swap, as the claim
does. A swap reveals only the other kind, which does not reverse at 180° anyway.
Row 4 sees both.

*Not a deciding row:* the shell between charged plates, since both sides expect
zero there. It remains a remark on point 2.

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
- [2] arXiv 1712.04283: read. arXiv 2510.00066, on boundary conditions: read.
- [3] Comment, Phys. Rev. Research 8, 028001 (2026), doi 10.1103/6qlw-cjr2, and
  [4] reply, 8, 028002 (2026), doi 10.1103/fwtw-h9xd, both CC BY 4.0: read by the
  planning session from copies supplied by the owner, not by this session.
- Not read: the 2016 theory paper and the 2018 null experiment, known only
  through [1] and [2].
- Ferrite thermal properties and heat-transfer ranges: open sources to be found.

## Compute, risks, time box

- **Compute:** 4 cores, 15 GB, no GPU; the trial suggests minutes per case.
- **Risks:** a trivial zero (hence the control and point 3);
  a thermal model with enough freedom to fit anything (hence fixed ranges and the
  solid cylinder as a joint condition); the offset may stay unexplained, and then the page says so.
- **Time box:** 4 million tokens, report at 2. Route B gets two attempts at the
  moving mesh; then Q1 rests on route A and a rest-frame finite-element run and
  is labelled weaker.

## Three figures

1. Emf against v_g/v_m: device, positive control, eq. (25) and the measured value.
2. Refitted offsets by orientation, shell and solid cylinder, with uncertainties.
3. Size of each error mechanism against the 17.3 µV needed, marked by whether it
   has the right symmetry and survives the controls.
