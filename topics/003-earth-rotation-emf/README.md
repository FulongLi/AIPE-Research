# 003 Voltage from Earth's rotation through its own magnetic field

State: software stage complete (hardware open). AIPE has built and measured nothing.
The calculations are ours; the measurements are the published ones of the authors.

## Question

A hollow ferrite rod at rest in a laboratory is reported to give a steady 17.3 ± 1.5 µV
that changes sign when the rod is turned round [1]. The authors explain it by the
Earth carrying the rod through the Earth's magnetic field.

- **Q1.** What does Maxwell's theory with Ohm's law give for the rod and its meter?
- **Q2.** Which unnoticed errors could give the published pattern, and what do the open
  data exclude?

That the theory gives zero was argued in 2017 [2] and again in 2026 [3]; the authors
answered that the field diffuses in the wall and keeps a current alive [4]. Ours is a
calculation that contains this diffusion and does not fix the current beforehand.

## Finding

**The published voltage is unexplained: standard theory gives none, and none of the
errors we could think of reproduces the pattern within the ranges we judged
plausible.** (This sentence was fixed before the errors were computed.)

**Q1: the theory gives zero.** Two solvers without common code put the device below
0.0001 µV, open, shorted and loaded, from two different starting fields. The diffusion in
the wall dies out: the two parts of the field's change, 8.4 T/s each, cancel. The same
solvers give 8.6 mV when the material slides through a magnetic shape at rest, which is
a real generator, and still see a slip of one part in 10,000. The proof takes one page:
[PROOF.md](PROOF.md).

![Voltage against slip](figures/fig1_slip.png)

*Calculation, cross-section of rod, return lead and meter. Not a measurement.*

**The published formula does not follow from its own equation.** Solved with the fields
matched at both surfaces of the wall, that equation gives 0.00007 µV where the formula,
eq. (25), gives 13.6 µV. A highly permeable wall takes in the flux offered from outside,
and currents in it hardly change the total: [EQ25.md](EQ25.md).

**Q2: the signal is in the data.** Our refit of the open data gives 16.7 µV for the part
that reverses (95 % interval 14.0 to 19.0). Three things in the data do not fit a simple
picture, on either side:

- The solid rod, the control that should read zero, is at −6.5 µV at 90° and −9.0 µV at
  270°. Its reversing part is zero within the interval (−4.2 to 2.5 µV).
- Voltage divided by current gives 1063 Ω from the slopes with temperature but 752 Ω from
  the reversing part, a ratio of 1.41 (1.10 to 1.78). In a linear circuit every
  source, wherever it sits, sees the same resistance. So this does not locate the
  source; it says that voltage and current runs were not under equal conditions, or that
  the intervals are still too narrow.
- At the second site the reversing part is 29 µV (24.8 to 37.1), larger than in the laboratory.

![Refitted offsets](figures/fig2_refit.png)

*Refit of open measurements (doi 10.5281/zenodo.14676436, CC BY 4.0).*

**The obvious suspect is not enough.** At 0° and 180° the rod is inclined and one end is 15 cm
higher; at 90° and 270° it is level. A vertical temperature difference in the room thus has
exactly the reported symmetry, and 0.041 K is all it takes. The authors correct for
temperature, so only an error of that correction counts. Of twelve error mechanisms ten
are excluded within our ranges. Two are undetermined, as their verdict changes with the ranges:

- *a probe that reads partly air:* it would need a share of about 0.24 on the hollow rod,
  another coupling on the solid one, and about half of the scan reaching the ferrite by radiation;
- *uneven material with a warm or cold spot in the room:* only with twice the assumed
  unevenness, spot and spread.

![Size of each error](figures/fig3_errors.png)

*Model with assumed ranges. "Excluded" means excluded within them.*

The claimed effect itself passes the same test easily. The test asks whether something
fits the published pattern, and the claim was made for that pattern, with a conductivity
taken from the signal. Whether the claim is possible is Q1.

## What would decide it

One rod of the published size, turned to two other positions ([HARDWARE-STAGE.md](HARDWARE-STAGE.md)):

| Position | Eq. (25) | A vertical temperature gradient |
| --- | --- | --- |
| level, north-south | 11.5 µV | drops out |
| inclined 32.5°, east-west | 1.4 µV | keeps its full effect |

**Power.** At best the published rod delivers 0.11 pW, about 2 nW per cubic metre of
ferrite. If eq. (25) held at the edge of its range, the best case we computed (tubes
0.2 mm across, thin wall) would give 2 mW per cubic metre. It would not be an energy source.

## Limits

- Q1 is a cross-section calculation with linear, homogeneous ferrite; the proof covers
  finite length, rotation and settled hysteresis, and a coarse 3-D case agrees.
- Most ranges in Q2 are our judgement; no source for them could be opened from here.
  "Excluded" depends on them. A strongly uneven temperature profile is covered only as one spot.
- The open data hold binned points, not runs. Neighbouring points are correlated, so even
  our intervals may be too narrow.
- In the deposited file of Fig. 5 the current series at 270° and 90° are identical; the
  published figure shows two different series. We left the 270° current series out.
- Conditions C1 to C5 of the test use published values known beforehand: an account of
  the publication, not a prediction.
- The 2026 comment and reply were read by the planning agent from copies supplied by the
  repository owner, not by the builder. The 2016 theory paper and the 2018 null
  experiment were not read; we know them through [1] and [2].

## Files

| File | Content |
| --- | --- |
| [PREREGISTRATION.md](PREREGISTRATION.md) | Questions, thresholds, conclusions, committed first (`30b1631`); dated additions |
| [PROOF.md](PROOF.md), [EQ25.md](EQ25.md) | The proof on one page; why eq. (25) does not follow |
| [claims.md](claims.md) | Every claim with evidence, tolerance and result file |
| [HARDWARE-STAGE.md](HARDWARE-STAGE.md) | Five experiments with sizes, instruments and criteria |
| [review/report.md](review/report.md) | The checker's independent calculation |
| [DESIGN.md](DESIGN.md), `design/` | Design note and planning estimates; not results |
| `data/`, `results/`, `figures/` | Open data with checksums, result files, figures |

## Reproduce

    python -m venv .venv && . .venv/bin/activate
    pip install -r requirements.lock
    python src/run_all.py                  # about 10 minutes on four cores
    python -m pytest tests -q              # seconds
    python review/check/run_all.py         # route B, about 25 minutes; optional

## References

1. "Experimental demonstration of electric power generation from Earth's rotation through
   its own magnetic field", Phys. Rev. Research 7, 013285 (2025),
   doi 10.1103/PhysRevResearch.7.013285.
2. "Refutation of [Chyba and Hand, Phys. Rev. Applied 6, 014017 (2016)]: No Electric Power
   can be Generated from Earth's Rotation through its Own Magnetic Field", arXiv 1712.04283.
3. Comment on [1], Phys. Rev. Research 8, 028001 (2026), doi 10.1103/6qlw-cjr2.
4. Reply to [3], Phys. Rev. Research 8, 028002 (2026), doi 10.1103/fwtw-h9xd.
5. "Comment on the 'Electric Power Generation from Earth's Rotation through its Own
   Magnetic Field'", arXiv 2510.00066 (boundary conditions).

No person has reviewed this topic. The checker is an automated agent in a separate context.
