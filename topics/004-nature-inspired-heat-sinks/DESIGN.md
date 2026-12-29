# 004 Nature-inspired heat sinks: design note (step 1, for criticism)

Nothing here is a result. Numbers marked (e) are planning estimates: `design/estimate.csv`, from `design/estimate.py` on
the correlations of AIPE-Thermal-Design `8d3d846`, one seed, no CFD.

## Question

Four TO-247 devices, 17.45 W each (secondary bridge of the 10 kW dual active bridge), sit on a 100 x 100 x 46 mm sink in
a duct, with air at 40 °C. At equal air power (flow times pressure drop, 0.358 W, that of AIPE's forced-air reference
sink) and equal envelope, how much does a printable nature-inspired shape lower the sink resistance, or the mass, against
straight and pin fins optimised with the same budget? The sources are discrete devices, not a power module.

**The estimates already move the question.**

| Sink at 0.358 W air power (e) | K/W |
| --- | --- |
| AIPE reference plate fins, 209 W/mK | 0.209 |
| Optimised plate fins, 209 W/mK, wall ≥ 0.5 mm, gap ≥ 1 mm | 0.158 |
| Optimised plate fins, printed and stress-relieved: 168 W/mK [1], wall ≥ 0.8 mm, gap ≥ 1.2 mm | 0.173 |
| The same as built, without heat treatment: 124 W/mK [1] | 0.195 |
| Same limits, perfect conductor (no fin or spreading loss) | 0.101 |

1. Optimising the plain fin alone gives 24 %, which a paper with a weak baseline would credit to its shape.
2. Printing costs about 10 % (lower conductivity, thicker walls), or 23 % without heat treatment. A printed shape must
   earn that back first.
3. Conduction accounts for about 0.07 of the 0.173 K/W, the air side for the rest.
4. Case and pad (0.558 K/W per device) add 9.7 K to the sink's 12.1 K: a 10 % better sink lowers the junction by 1.2 K.

**The weak baseline is visible in print.** One simulation study ranks a lattice first, its temperature after 15 s
about 28 % (in °C) below the best fins, but at equal air speed and 161 Pa against 50 Pa [2]. Another reports printed minimal-surface sinks ahead of
pin fins in equal volume. It gives the lattices twice the surface, sets one fixed film coefficient in its simulation, and
I found no pressure drop in its text [3].

**Metric.** R = (mean temperature of the hottest footprint − inlet air) / total heat. Also reported: junction rise, and
mass at equal R. Secondary condition: AIPE's generic fan curve instead of equal air power.

## Outcomes (proposed thresholds)

Two baselines, two questions. **B1**: plate and pin fins with the same alloy and print limits (does the *shape* help?).
**B2**: conventional plate fins, 209 W/mK, wall ≥ 1 mm, gap ≥ 2 mm (does *printing it* help the buyer?). For the gain g
with uncertainty u, against the better of plate and pin:

- **confirmed**: g − u ≥ 5 % in R (or ≥ 15 % in mass at equal R);
- **refuted**: g + u < 5 % in R and < 15 % in mass;
- **inconclusive**: anything else.

Each family gets its own verdict; all are published. I expect a gain over B1 from conduction, little or none over B2.

## Choice of cooling: forced air

The ducted domain is small, air power is well defined, and AIPE has a reference sink. Natural convection may leave more
room for free shapes, but needs the surrounding air, radiation and long transients per design: a follow-up, no claim here.

## Families, three to five parameters each

| Family | Mechanism to test | How it could fail |
| --- | --- | --- |
| **Veins**: fins that branch and taper away from the devices, constant along the flow | carries heat with less metal | uneven gaps let air bypass; can also be extruded, so may not need printing |
| **Gills**: thin lamellae across the flow, fed by tapered inlet and outlet channels | short air path keeps the boundary layer thin; large inlet area lowers velocity | header pressure loss; less height for lamellae |
| **Gyroid sheet** (butterfly wing), graded in period and wall | mixing and area in all directions | pressure drop; longer conduction path |

Left out: shark-skin riblets, which act on turbulent drag, while the optimised fins run at Re ≈ 700 (e); full 3-D
topology optimisation, which would have to resolve sub-millimetre walls in every iteration on 4 cores.

The pin family includes elongated, staggered pins. That covers offset-strip fins, the conventional cousin of the gills.

Conductivity of printed AlSi10Mg: 168 W/mK stress-relieved, varied from 124 (as built) to 183 (hardened) [1]; that paper
derives it from electrical conductivity. **Assumed, not sourced:** wall ≥ 0.8 mm, gap ≥ 1.2 mm, overhang ≤ 45° from
vertical, no closed voids.

## Method

1. **Anchors.** OpenFOAM against closed forms for parallel plates (friction and both Nusselt limits, within 2 %), then
   developing flow against AIPE's plate-fin correlation. Measured anchor: air pressure drop of plain fins, 3.5 and 5.3 mm
   pitch, within 10 % [4]. Its data exist only as plots, so I would read points off for the comparison and publish the
   deviation, not the points. A measured resistance of a whole sink is still missing.
2. **Reduced model** (Python/SciPy): the sink as an anisotropic porous block on a solid base, air and metal temperatures
   separate, all four footprints. Flow and heat-transfer closures come from OpenFOAM unit cells for *every* family,
   baselines included, so no family has a privileged model.
3. **Search.** Plate, pin, veins, gills, gyroid: 300 evaluations each, ten seeds, same optimiser; median and range.
4. **Verification.** The best two of each family in conjugate OpenFOAM (Ubuntu 1912.200626) on a full-height,
   full-length strip, on two meshes, plus a third for the winner and the best baseline. If reduced model and CFD rank
   designs differently, each family gets one equal correction round. Verdicts use CFD, not the reduced model.
5. **u** combines mesh error, iteration or time-averaging error, and the strip-to-full-sink step.
6. **Cause of the gain.** Exchange film, area, fin conduction, spreading and flow one at a time, averaged over the order.
7. **Sensitivity.** Conductivity; roughness as lost gap (0 to 0.15 mm per wall) and added friction (up to 1.5x).

**Limit to accept now:** the whole sink cannot be resolved here. Sideways spreading between strips comes from the reduced
model, checked against a separate conduction solution for the plate fin.

## Who builds, who checks

I build. One checker in a fresh context gets claims, geometry files and inputs, not my code. It recomputes the plate fin
from closed forms, writes its own reduced model, meshes the winner and best baseline itself, and tries to beat the
baseline. A better baseline that it finds replaces mine as a dated deviation.

## Inputs and rights

AIPE-Thermal-Design `8d3d846` (loads, reference sink, fan curve, correlations) and AIPE-Workflows `df09ed6` (converter
example), both MIT. The loads derive from database and reference-design values and are not measured. Geometry is our own.

## Compute on 4 cores

Timed: a 104 k-cell gyroid strip with metal and air took 19 s for 300 iterations; 480 k cells took 70 s for 207. That is
0.6 to 0.7 µs per cell and iteration. A 4 M-cell strip at 1500 iterations is therefore about 1.2 h.

Estimated hours: unit cells 8; search 2 (15 000 evaluations at an assumed 2 s); strips 20; time-dependent checks 15.

**Time box:** 60 h of solver time or 4 million tokens. If the anchors still fail after 10 h, the topic closes as
inconclusive. A check command on stored results runs in minutes.

## Risks

- **Unsteady flow.** The steady solver was still converging at 0.5 m/s inlet speed but stalled at 1.0 and 2.5 m/s
  (different meshes, stair-step walls); the baseline sees about 2.2 m/s (e). If the gyroid's time-dependent runs do not
  fit the time box, its verdict is inconclusive.
- **Literature partly read.** [1] to [4] were opened; the figures were not examined. The printed-copper study in your
  brief and the topology-optimisation comparisons sit on hosts still blocked, so they are not cited. Roughness of printed
  channels is unsourced.
- **Small effect.** 5 % of R is 0.6 K at 70 W, so the hardware test needs more heat.

## Hardware stage (sketch)

Three pieces: best printed plate or pin fin, best nature-inspired sink, extruded B2, with STL files from the code. At 200 W
in a duct, 5 % of R is about 1.7 K, against an assumed 0.2 K for matched thermocouples. First, and cheapest: the
conductivity of a printed coupon.

## Page: three figures

(1) Resistance against mass for all families at equal air power, with u and the unoptimised reference. (2) The gain split
by cause. (3) Gain against printed conductivity and roughness, showing where it vanishes.

## Decisions I need from you

1. Is the pressure-drop anchor [4] enough beside closed forms, or do you know a measured, ducted plate-fin resistance? If
   not, the claims will say "the simulation shows" and name no measured agreement on resistance.
2. The 5 % and 15 % thresholds, and whether the headline is against B1 (my proposal, with B2 beside it) or B2.
3. If compute runs short, I would drop the gyroid's time-dependent runs first. Agreed?

## References (opened)

1. Unravelling the multi-scale structure–property relationship of laser powder bed fusion processed and heat-treated
   AlSi10Mg, *Scientific Reports*, 2021, 10.1038/s41598-021-85047-2 (table 2).
2. Evaluation of Active Heat Sinks Design under Forced Convection—Effect of Geometric and Boundary Parameters,
   *Materials*, 2021, 10.3390/ma14082041.
3. Heat transfer performance of compact TPMS lattice heat sinks via metal additive manufacturing, *Progress in Additive
   Manufacturing*, 2025, 10.1007/s40964-025-01366-0.
4. Numerical and Experimental Study of Air-to-Air Plate Heat Exchangers with Plain and Offset Strip Fin Shapes,
   *Energies*, 2020, 10.3390/en13215710.
