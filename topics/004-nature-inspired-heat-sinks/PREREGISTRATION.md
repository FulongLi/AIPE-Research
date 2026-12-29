# Pre-registration: 004 Nature-inspired heat sinks

Committed before any nature-inspired design has been evaluated. Changes go under "Deviations" with a date.

**Already run and known** (disclosed):

- planning estimates for plate fins with the correlations of AIPE-Thermal-Design (`design/estimate.csv`, one seed);
- a timing case of an 8 mm gyroid on coarse stair-step meshes, and from its pressure drop a rough flow estimate
  (`design/gyroid_bound.csv`);
- the closed-form anchor (`results/anchor_plates.json`, passed);
- a prototype of the reduced model on one plate fin, for timing (`design/reduced_timing.json`).

The thresholds were set knowing these. No veins or gills have been computed in any form.

## Question

Four TO-247 devices, 17.446 W each, sit on a 100 x 100 x 46 mm sink (base included) that fills a duct; air enters at 40 °C.
At equal air power and equal envelope, how much does a printable nature-inspired shape lower the sink's thermal resistance,
or its mass, (B1) against conventional shapes printed in the same alloy, and (B2) against the best conventional sink? And
where, over air power and heat-source layout, would there be more to win?

## Hypotheses

- **H1.** Roots lower R against B1 by at least 5 %, through conduction.
- **H2.** No family lowers R against B2 by 5 %.
- **H3.** The gyroid, even stretched along the flow, does not lower R against B1 by 5 %.

## Metrics

- **R** = (area-mean temperature of the hottest device footprint − inlet air temperature) / 69.785 W, in K/W.
- **Air power** = volume flow x static pressure drop across the sink. Nominal 0.358 W.
- **Mass** of the drawn metal, base included, density 2700 kg/m³ for every design.
- **Gain** g = 1 − (value of the family) / (value of the baseline), in percent.
- Also reported: junction rise (case and pad 0.558 K/W per device), pressure drop, flow.

## Designs

Every design has a base of at least 2 mm. "Printed" means walls ≥ 1.0 mm and gaps ≥ 1.2 mm as drawn, 168 W/mK.

| | Free parameters |
| --- | --- |
| **B1 plate** | fin thickness at root and tip, gap in the device zone and outside it, base thickness under and between devices (6) |
| **B1 pin** | width, elongation along the flow 1 to 10, pitch along and across, stagger, base thickness (6) |
| **B2 bonded** | as B1 plate, 209 W/mK, wall ≥ 0.5 mm, gap ≥ 1.0 mm and ≥ 1/60 of fin height [1], no lost gap; joint resistance ignored, which favours B2 |
| **B2 extruded** | as above with wall ≥ 1.0 mm, gap ≥ 2.0 mm; shown beside it, no verdict |
| **Roots** | ribs branching from the four footprints through the base and up into the fins, in 3-D: rib height and width at the device, branching levels 0 to 3, width ratio per level, fin thickness, gap (6 to 7) |
| **Gills** | lamella thickness, gap and length along the air path, number of inlet and outlet wedges, wedge taper, base thickness (6) |
| **Gyroid sheet** | period across, stretch along the flow 1 to 6, wall at base and at top, period grading, base thickness (6) |

Roots with zero branching levels are the control that separates branching from merely adding metal locally. The baseline of a
kind is the better of its designs: B1 is the better of plate and pin.

**Lost gap.** Printed channels are narrower than drawn. Nominal 0.30 mm per wall, band 0.05 to 0.35 mm, applied to B1 and to
all families. From [2]: a 2 mm channel is predicted to keep 1.37 or 1.29 mm (two evaluations) of clear diameter at 1000 mm
length, all channels lose 0.5 to 0.7 mm of diameter over 50 mm, and the mean profile roughness is about 0.045 mm. These are
line-of-sight values of round channels with overhanging walls, so for an upright gap the nominal value is probably
pessimistic. Model: the wall grows by the loss on each side, the added layer carries no heat and has no mass. The optimiser
knows the loss and may draw wider gaps.

**Conductivity.** 168 W/mK stress-relieved, band 124 (as built) to 183 (hardened) [3], the same treatment for all printed
designs. Values come from electrical conductivity of bulk samples; thin walls are assumed to lie inside the band.

**Assumptions without a source:** bonded wall ≥ 0.5 mm (varied: 0.8, 1.0); extruded limits; printed gap ≥ 1.2 mm; overhang
≤ 45° from vertical, a design rule we impose. Printed walls of 1 mm have been made at 97 to 99 % density [4]; that shows
they are feasible, not that they are the limit (varied: 0.5, 0.8).

## Method

1. **Reduced model.** Half sink; metal and air temperatures separate; Darcy-Forchheimer flow; real footprints; 24 x 12 x 11
   cells. Closures (drag, film coefficient, conductivity) from OpenFOAM unit cells for every family and baseline; for plates,
   pins and gills they depend on the distance from the leading edge. Gills get an explicit inlet and outlet channel model.
2. **Search.** Front of R against mass with NSGA-II, population 40, 600 evaluations, ten seeds (1 to 10) for each of the
   seven design types; median and range reported. All types are extended together in steps of 200, to at most 1800, until
   the median hypervolume grows by less than 1 % in the last step. Done at 1/3, 1 and 3 times the nominal air power and on
   AIPE's generic curve of two 60 mm fans.
3. **Screen.** A design whose air heating alone, 1/(ρ·c_p·flow), exceeds the R of B1 is dropped without CFD and counted.
4. **Freeze.** For each type the design that the reduced model ranks first, for R and for mass, is committed before its CFD.
   Verdicts use that design only. The second-ranked design is also computed and reported but cannot replace the first.
5. **CFD.** Conjugate OpenFOAM 1912.200626 (`chtMultiRegionSimpleFoam`), laminar, constant properties at 325 K, on a
   full-length, full-height strip with uniform base flux, two meshes with cell size ratio at least 1.3, a third for B1, B2
   and the leading family. Then 3-D conduction in the whole real sink with the local film coefficients and air
   temperatures of the strip (for roots: strips at three or more local cross-sections). Flow is adjusted until air power is
   within 1 % of nominal. This chain gives R; the reduced model gives no verdict at the nominal point.
6. **Steady or not.** A value counts if R and pressure drop change by less than 0.5 % over the last 500 iterations, or
   between two successive averaging windows of a time-dependent run, each at least five flow-through times. The same rule
   holds for baselines and families. Otherwise the design is "not determined", leaves the ranking, and its verdict is
   inconclusive.
7. **Cause of the gain.** R split into air heating, film, fin conduction, base and spreading, by exchanging one at a time and
   averaging over the order; each as a share of what a perfect film or a perfect metal could still win.
8. **Sensitivity** of the frozen designs, reduced model: conductivity, lost gap, wall limits, friction up to 1.5x (once with no
   gain in heat transfer, once with an equal gain as the upper bound).

**Uncertainty u** of a gain: the sum of absolute values, each as a paired difference between family and baseline, of (a) the
change from second-finest to finest mesh, (b) the change in the steadiness test, (c) the strip step. For (c), one coarse
full-width conjugate case each for B1 and the leading family is compared with strip plus conduction at the same resolution.
Material and roughness bands are not in u; they are shown as sensitivity, because they shift all printed designs together.
Against B2 they do not cancel, so the B2 verdict is repeated at both ends of the lost-gap band.

## Gates, in order

| | Pass | If it fails |
| --- | --- | --- |
| **G0** closed forms: parallel plates, friction and two Nusselt limits | within 2 % on two meshes | done: within 0.5 % |
| **G1** measured plate fin RF-7 of [5]: 7 fins, AlSi12, 3.7 m/s in a 40 x 50 mm duct, with k-ω SST as in the source | within 10 % of the measurement (8 % above the source's 1.04 K/W, so about 1.13) and within 7 % of the source's simulation | two repairs, then stop |
| **G2** u on the baseline, before any family is run | (a) + (b) + (c) for B1 at most 2 % | **stop and report to the planning session** |
| **G3** each type's reduced model against one CFD strip, before its search | R within 10 %, pressure drop within 15 % | improve that closure once; then proceed and publish the error |

G1 also gets a laminar run, reported either way. The measurement's own uncertainty is about 6 % (5 % sensor calibration, 1 K).
A second check, no gate: measured pressure drop of plain fins in air [6], read from plots; only the deviation is published.

## Outcomes at the nominal point

For each family, separately against B1 and against B2, and separately for R and for mass:

| | R | Mass, at the R that is 10 % above the baseline's best |
| --- | --- | --- |
| Confirmed | g − u ≥ 5 % | g − u ≥ 15 % |
| Refuted | g + u < 5 % | g + u < 15 % |
| Inconclusive | otherwise | otherwise |

R is the primary metric. That makes twelve verdicts; all are published together with this count. The headline names B1 and B2
in one sentence, and a gain over B1 with a loss against B2 is never called "better". Mass gains at 5 % and 20 % above the
baseline's best R are reported without a verdict. H1 to H3 are judged by the R verdicts: "confirmed" supports H1 for roots,
"refuted" for every family supports H2, "refuted" for the gyroid supports H3.

## Map: where would a shape win?

Reduced model only, no verdict, labelled "the model predicts". For B1, B2 and each family's best design, optimised again at
each point: air power 1/3, 1, 3 and 10 times nominal; the same heat in four footprints or in one central footprint of
16 x 20 mm. Shown: shares of air heating, film and conduction, and the winnable part. Points outside the laminar range of the
closures are marked, not hidden. Natural convection is discussed in words only.

## Data

| Data | Source | Version | Licence | Held out |
| --- | --- | --- | --- | --- |
| Loads, reference sink, fan curve, correlations | AIPE-Thermal-Design | `8d3d846` | MIT | no |
| Converter example | AIPE-Workflows | `df09ed6` | MIT | no |
| Measured R of RF-7 | [5], stated in its text | v1 | cited value, nothing copied | known beforehand |
| Material, wall and gap values | [1] to [4] | as listed | cited values | no |
| Checker's own recomputation | `review/` | this topic | CC BY 4.0 | yes, compared once |

## Checker

A fresh context gets this file, the frozen geometry (STL and parameters) and the claims, not `src/`. It (i) recomputes the
plate-fin baselines from closed forms, (ii) writes its own reduced model, (iii) meshes B1, B2 and the leading family itself,
and (iv) spends 600 evaluations of its own optimiser on beating B1 and B2. Agreement: R within 5 % and the same verdict. If it
finds a baseline better by more than 1 %, that baseline replaces mine as a dated deviation and the verdicts are redone.

## Validity envelope

Laminar flow, uniform inflow without turbulence, sink fills the duct (no bypass), 40 °C air, steady heat, no radiation,
constant air properties, no contact resistance in the pads beyond the stated 0.1 K/W, isotropic metal. Roughness is modelled,
not resolved. No claim for other sizes, natural convection, fouling, strength or cost.

## Budget

Timed on 4 cores: 0.24 s per reduced evaluation on one core (0.6 % from a grid twice as fine); 0.6 to 0.7 µs per CFD cell and
iteration. Estimated hours: unit cells 10, search 3 to 9, strips 20, full-width cases 5, time-dependent runs 12, map 1.
Box: 60 h of solver time or 4 million tokens. The gyroid gets the reserve first. If verdicts are missing at the end, they are
inconclusive for want of compute, and the page says so.

## Hardware stage

Three pieces: best printed baseline, leading family, bonded sink. Predictions are computed at 200 W, not scaled from 70 W.
Before them, a printed coupon for conductivity and clear gap, since these two decide the B2 verdict.

## References (opened; figures not examined)

1. Explicit formulas for forced convection in a shrouded longitudinal-fin heat sink with clearance, arXiv 2412.09288. It
   quotes the range 1/60 (bonding) to 1/6 (die casting) from an article on the manufacturability of ducted forced-air heat
   sinks (*Electronics Cooling*, 2007) that was not opened.
2. Characterization of Geometry and Surface Texture of AlSi10Mg Laser Powder Bed Fusion Channels Using X-ray Computed
   Tomography, *Applied Sciences*, 2021, 10.3390/app11094304.
3. Unravelling the multi-scale structure–property relationship of laser powder bed fusion processed and heat-treated
   AlSi10Mg, *Scientific Reports*, 2021, 10.1038/s41598-021-85047-2.
4. Multi-Response Process-Thickness-Property Optimization of Thin-Walled AlSi10Mg Alloy Fabricated by Laser Powder Bed
   Fusion, *Journal of Manufacturing and Materials Processing*, 10.3390/jmmp10110490.
5. Topology Optimization of Air-Cooled Heat Sinks: Design Strategies, Numerical Simulation, and Experimental Validation,
   arXiv 2612.24937v1 (preprint).
6. Numerical and Experimental Study of Air-to-Air Plate Heat Exchangers with Plain and Offset Strip Fin Shapes, *Energies*,
   2020, 10.3390/en13215710.

## Deviations

**2026-12-29, three additions asked for by the planning session on approving this file.** Nothing nature-inspired had been
evaluated.

1. *Bonded joint.* B2 ignores the joint resistance. Its size, with judged values: 44 fins of 0.5 mm in grooves 2 mm deep,
   0.1 mm of adhesive at 1 W/mK, give a bonded area of 44 x 0.1 m x 4.5 mm = 0.020 m² and 0.005 K/W, about 3 % of
   0.158 K/W. Glued on their edges only, without grooves, it would be 0.045 K/W, about 29 %. B2 is therefore favoured by
   about 3 % if the fins sit in grooves. This is stated once on the page and changes no verdict.
2. *The measured example.* [5] measured free shapes against its own plate fin (RF-7). At equal air speed the best 2-D
   shape measured 17 % above its simulated 1.02 K/W, so about 1.19, against about 1.13 for the plate fin: no gain. The best
   3-D shape is simulated at 0.87 against 1.04 K/W, 16 % lower, but at 28.1 against 11.2 Pa, that is 2.5 times the air
   power at that speed; its measured value lies within the 1 to 5 % deviation the source gives for its group. Pressure drop
   was simulated only, and no comparison at equal air power is given. We quote it in those words.
3. *The page's sentence, fixed now.* R verdicts at the nominal point, best family F:
   - confirmed against B1 and B2: "At equal air power, F lowers the sink's thermal resistance by x % against the best printed
     fins and by y % against the best conventional sink."
   - confirmed against B1 only: "F beats fins printed in the same alloy by x %, but not the best conventional sink, which
     stays y % better [or: equal within the uncertainty]; the shape helps, printing it does not."
   - confirmed against B2 only (possible if the printed fins themselves beat B2): "Printing helps here, the shape does not."
   - confirmed against neither, all refuted: "At equal air power no nature-inspired shape we tried beats well-optimised fins
     by 5 %."
   - inconclusive or not determined: "The simulations cannot decide for F", with the reason; no other family's verdict is
     used to fill the gap.
   - if the B2 verdict differs between 0.05 and 0.35 mm of lost gap: "Whether F beats the best conventional sink depends on
     the clear gap the printer keeps; the break-even is x mm per wall." The break-even x is computed in every case and
     reported if it lies inside the band.

**2026-12-29, gate G2 failed as first evaluated.** u = 3.0 % against the limit of 2 %, taking the largest strip step of
three meshes (0.7, 2.7 and 1.5 %). No family has been run. Diagnosis from the stored fields
(`results/g2/footprint_check.json`): the full-width grids had no lines on the device outlines, so they heated other
areas than the strip chain; on the middle mesh the two devices received 46 and 54 % of the heat instead of 50 and 50. With the
same heated areas on both sides the strip step is 1.1, 0.6 and 0.6 %. This explanation was found after the failure, so the
full-width case is repeated on grids aligned with the devices, and both evaluations are published. Whether the gate counts as
passed is decided by the planning session. From here on every full-width grid is aligned.
