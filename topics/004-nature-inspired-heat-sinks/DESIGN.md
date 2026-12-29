# 004 Nature-inspired heat sinks: design note (step 1, third version, after the first referee round)

**Superseded by `PREREGISTRATION.md`; kept as history.** Nothing here is a result. (e) marks planning estimates: `design/estimate.csv` (AIPE-Thermal-Design `8d3d846` correlations,
one seed) and `design/gyroid_bound.csv` (two coarse flow runs). Answers to referees: `design/referee-answers.md`.

## Question

Four TO-247 devices, 17.45 W each (secondary bridge of the 10 kW dual active bridge), sit on a 100 x 100 x 46 mm sink in
a duct, air at 40 °C. At equal air power (flow times pressure drop, 0.358 W, AIPE's forced-air reference sink) and equal
envelope, how much does a printable nature-inspired shape lower sink resistance R, or mass, against conventional fins
optimised with the same budget?

| Sink at 0.358 W air power (e) | R, K/W |
| --- | --- |
| AIPE reference plate fins, not optimised | 0.209 |
| Optimised extruded fins: 209 W/mK, wall ≥ 1 mm, gap ≥ 2 mm | 0.168 |
| Optimised fine fins (bonded or skived): 209 W/mK, wall ≥ 0.5 mm, gap ≥ 1 mm | 0.158 |
| Optimised printed plate fins, stress-relieved: 168 W/mK [1], wall ≥ 1 mm, gap ≥ 1.2 mm | 0.177 |
| The same as built, 124 W/mK [1] | 0.197 |
| The printed fins with 0.15 / 0.30 mm of gap lost at each wall | 0.192 / 0.226 |

1. **Optimising plain fins alone gives 24 %.** A paper with a weak baseline credits that to its shape. One study ranks a
   lattice first at equal air speed, but at 161 Pa against 50 Pa for the best fins [2].
2. **Printing starts 12 % behind** the fine fins. A shape needs 10 % over printed plate fins to draw level.
3. **Over half of R is air heating up** (0.097 of 0.177), which only more flow reduces. Metal conduction is about 0.07.
4. **The isotropic gyroid probably cannot win here.** At equal air power an 8 mm gyroid passes about 3.2 L/s against 9.3
   for the plate fins; air heating alone then costs 0.28 K/W, and still 0.20 at 20 mm period. It must be stretched.
5. **5 % of R is only 0.6 K at the junction**, of a 22 K rise, because case and pad take 9.7 K. The page says so.

**Metrics.** R = (mean temperature of the hottest footprint − inlet air) / total heat; mass at equal R; junction rise.

## Outcomes

- **B1, does the shape help?** Printed plate and pin fins, same alloy and print limits as the families.
- **B2, does printing help the buyer?** The best conventional sink: fine fins, with extruded shown beside it.

Gain g with uncertainty u, against the better baseline of each kind. The verdicts on R and on mass are separate:

| | R at 0.358 W | Mass at R 10 % above the baseline's best |
| --- | --- | --- |
| Confirmed | g − u ≥ 5 % | g − u ≥ 15 % |
| Refuted | g + u < 5 % | g + u < 15 % |
| Inconclusive | otherwise | otherwise |

The headline names B1 and B2 in one sentence; a gain over B1 with a loss against B2 is never called "better". With three
families and two metrics there are six chances to confirm; all six are published. **Gate:** u is measured on the baseline
first, as a paired difference. If it exceeds 2 %, method or threshold changes before any family is run.

## Families and baselines

| | Mechanism | Needs printing? |
| --- | --- | --- |
| **Roots and veins**: ribs that branch from the four footprints through the base and up into the fins, in 3-D | spreads heat with less metal | yes |
| **Gills**: thin lamellae across the flow, tapered inlet and outlet channels | short air paths, lower velocity | mostly |
| **Gyroid sheet**, graded, stretched along the flow | mixing and area | yes |

The former vein family, constant along the flow, can be extruded, so it moves to the baseline. Plate fins may have taper,
pitch by zone and a base thicker under the devices. Pins may be elongated and staggered, which covers offset strips.
Parameter counts are published and kept similar. Forced air is chosen because the duct keeps the domain small and air
power defined. Natural convection is a follow-up. Riblets act on turbulent drag, but here Re ≈ 750 (e).

**Print limits.** Wall ≥ 1 mm: such walls were printed at 97 to 99 % density [3]. Printed channels of 1 to 9 mm are
predicted to lose 0.5 to 0.7 mm of clear diameter over 50 mm [4]. Gap ≥ 1.2 mm and overhang ≤ 45° are not yet sourced.

## Method

1. **Anchors.** Parallel plates against closed forms (friction, both Nusselt limits; 2 %). Measured pressure drop of plain
   fins in air [5] within 10 %, read from plots with the reading error stated. No measured thermal resistance was found,
   so the page will say that none was reproduced.
2. **Reduced model** (Python/SciPy): porous block on a solid base, separate air and metal temperatures, real footprints,
   closures from OpenFOAM unit cells for every family and baseline.
3. **Search** for the front of R against mass: 600 evaluations, ten seeds per family; all extended until the curves are
   flat. Repeated at one third and three times the air power, and on the fan curve.
4. **Screen.** A design whose air heating alone exceeds B1's R is discarded without CFD, and counted.
5. **CFD.** Best two per family and baseline: conjugate OpenFOAM (1912.200626) on a full-height, full-length strip, two
   meshes, a third for winner and best baseline. Then 3-D conduction in the **whole real sink** with film coefficients and
   air temperatures from the strip. The strip step is measured with one coarse full-width case each for plate fin and
   winner. Verdicts use this chain, not the reduced model.
6. **Steady or not.** A value counts if R and pressure drop change by less than 0.5 % over the last 500 iterations, or
   between two successive averaging windows. Otherwise the design is "not determined" and leaves the ranking.
7. **Cause of the gain.** R split into air heating, film, fin conduction and spreading, each as a share of what a perfect
   film or perfect metal could still win.
8. **Sensitivity.** Conductivity 124 to 183 W/mK; gap loss 0 to 0.3 mm per wall, with and without compensation in the
   drawing; friction up to 1.5x, once with no gain in heat transfer and once with an equal gain as the upper bound.

## Who builds, who checks

I build. One checker in a fresh context gets claims, geometry and inputs, not my code: closed-form plate fin, own reduced
model, own meshes of winner and best baseline, and an attempt to beat the baseline, which replaces mine if it succeeds.

## Compute, time box, risks

Timed: 0.6 to 0.7 µs per cell and iteration on 4 cores, so 1.2 h for 4 M cells and 1500 iterations. Estimated hours: unit
cells 10, search 13 (assuming 2 s per evaluation, not yet timed), strips 20, full-width 5, time-dependent 12.
**Box:** 60 h of solver time or 4 million tokens; closed as inconclusive if anchors fail after 10 h. The gyroid gets the
reserve first; if it does not fit, its verdict is inconclusive.

- The steady solver was still converging at 0.5 m/s but stalled at 1.0 and 2.5 m/s on coarse meshes; the gyroid sits near
  0.8 to 1.2 m/s (e).
- Lost gap may decide the sign of the result; [4] did not study fin arrays.
- Limits of bonded and skived fins are my assumptions. They need an opened source before pre-registration.

## Hardware stage and page

**Pieces:** best printed baseline, best nature-inspired sink, conventional fine-fin sink; STL from the code. At 200 W, 5 %
of R is about 1.8 K, against an assumed 0.2 K for matched thermocouples. First and cheapest: conductivity and clear gap
of a printed coupon.

**Figures:** (1) R against mass for all families at equal air power, with u; (2) where R comes from and what is winnable;
(3) gain against lost gap and conductivity, showing where it vanishes.

**Inputs:** AIPE-Thermal-Design `8d3d846`, AIPE-Workflows `df09ed6`, both MIT; loads are derived, not measured.

## References (text opened, figures not examined)

1. Unravelling the multi-scale structure–property relationship of laser powder bed fusion processed and heat-treated
   AlSi10Mg, *Scientific Reports*, 2021, 10.1038/s41598-021-85047-2. Conductivity derived from electrical conductivity.
2. Evaluation of Active Heat Sinks Design under Forced Convection—Effect of Geometric and Boundary Parameters,
   *Materials*, 2021, 10.3390/ma14082041.
3. Multi-Response Process-Thickness-Property Optimization of Thin-Walled AlSi10Mg Alloy Fabricated by Laser Powder Bed
   Fusion, *Journal of Manufacturing and Materials Processing*, 10.3390/jmmp10110490.
4. Characterization of Geometry and Surface Texture of AlSi10Mg Laser Powder Bed Fusion Channels Using X-ray Computed
   Tomography, *Applied Sciences*, 2021, 10.3390/app11094304.
5. Numerical and Experimental Study of Air-to-Air Plate Heat Exchangers with Plain and Offset Strip Fin Shapes,
   *Energies*, 2020, 10.3390/en13215710.
