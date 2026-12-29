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
| Optimised plate fins, "printed": 150 W/mK, wall ≥ 0.8 mm, gap ≥ 1.2 mm | 0.181 |
| Same limits, perfect conductor (no fin or spreading loss) | 0.101 |

1. Optimising the plain fin alone gives 24 %. A paper that skips this step can credit that gain to its shape.
2. Printing costs about 14 % through lower conductivity and thicker walls. A printed shape must earn that back first.
3. Conduction accounts for about 0.08 of the 0.181 K/W. The air side is the rest, so both need a candidate.
4. Case and pad resistance (0.558 K/W per device) add 9.7 K, against 12.6 K for the printed sink. A 10 % better sink
   lowers the junction by only 1.3 K. We report both figures.

**Metric.** R = (mean temperature of the hottest footprint − inlet air) / total heat. Also reported: junction rise, and
mass at equal R. Secondary condition: AIPE's generic fan curve instead of equal air power.

## Outcomes (proposed thresholds)

Two baselines, two questions. **B1**: plate and pin fins with the same alloy and print limits (does the *shape* help?).
**B2**: conventional plate fins, 209 W/mK, wall ≥ 1 mm, gap ≥ 2 mm (does *printing it* help the buyer?). For the gain g
with uncertainty u, against the better of plate and pin:

- **confirmed**: g − u ≥ 5 % in R (or ≥ 15 % in mass at equal R);
- **refuted**: g + u < 5 % in R and < 15 % in mass;
- **inconclusive**: anything else.

Each family gets its own verdict; all are published. My expectation: a gain against B1 from the conduction side, little or
none against B2.

## Choice of cooling: forced air

The flow is ducted, so the domain is small, air power is well defined, and AIPE has a reference sink. Natural convection
may leave more room for free shapes, but it needs the surrounding air, radiation and long transients for every design. It
is a follow-up and nothing here will be claimed for it.

## Families, three to five parameters each

| Family | Mechanism to test | How it could fail |
| --- | --- | --- |
| **Veins**: fins that branch and taper away from the devices, constant along the flow | carries heat with less metal | uneven gaps let air bypass; can also be extruded, so may not need printing |
| **Gills**: thin lamellae across the flow, fed by tapered inlet and outlet channels | short air path keeps the boundary layer thin; large inlet area lowers velocity | header pressure loss; less height for lamellae |
| **Gyroid sheet** (butterfly wing), graded in period and wall | mixing and area in all directions | pressure drop; longer conduction path |

Left out: shark-skin riblets, which act on turbulent drag, while the optimised fins run at Re ≈ 700 (e); full 3-D
topology optimisation, which would have to resolve sub-millimetre walls in every iteration on 4 cores.

Assumed print limits (B1 and families): wall ≥ 0.8 mm, gap ≥ 1.2 mm, overhang ≤ 45° from vertical, no closed voids.
Conductivity 150 W/mK, varied 110 to 180. **These are assumptions, not sourced values** (see Risks).

## Method

1. **Anchors.** OpenFOAM against closed forms for parallel plates (friction and both Nusselt limits, within 2 %), then
   developing flow against AIPE's plate-fin correlation. A published measurement is still needed (see Risks).
2. **Reduced model** (Python/SciPy): the sink as an anisotropic porous block on a solid base, air and metal temperatures
   separate, all four footprints. Flow and heat-transfer closures come from OpenFOAM unit cells for *every* family,
   baselines included, so no family has a privileged model.
3. **Search.** Plate, pin, veins, gills, gyroid: 300 evaluations each, ten seeds, same optimiser; median and range.
4. **Verification.** The best two of each family in conjugate OpenFOAM (Ubuntu 1912.200626) on a full-height,
   full-length strip, on two meshes, plus a third for the winner and the best baseline. If reduced model and CFD rank
   designs differently, each family gets one equal correction round. Verdicts use CFD, not the reduced model.
5. **u** combines mesh error, iteration or time-averaging error, and the strip-to-full-sink step.
6. **Cause of the gain.** Re-solve with film, area, fin conduction and spreading exchanged one at a time, averaged over
   the order of exchange; pressure drop enters through the flow at equal air power.
7. **Sensitivity.** Conductivity; roughness as lost gap (0 to 0.15 mm per wall) and as added friction (up to 1.5x).

**Limit to accept now:** the whole sink cannot be resolved here. Sideways spreading between strips comes from the reduced
model, checked against a separate conduction solution for the plate fin.

## Who builds, who checks

I build. One checker in a fresh context gets the claims, the geometry files and the inputs, not my code. It recomputes the
plate-fin baseline from closed forms, writes its own reduced model, meshes the winner and best baseline itself, and tries
to beat the baseline with its own optimiser. A better baseline that it finds replaces mine as a dated deviation.

## Inputs and rights

AIPE-Thermal-Design `8d3d846` (loads, reference sink, fan curve, correlations) and AIPE-Workflows `df09ed6` (converter
example), both MIT. The loads derive from database and reference-design values and are not measured. Geometry is our own.

## Compute on 4 cores

Timed: a 104 k-cell gyroid strip with metal and air took 19 s for 300 iterations; 480 k cells took 70 s for 207. That is
0.6 to 0.7 µs per cell and iteration. A 4 M-cell strip at 1500 iterations is therefore about 1.2 h.

| Step | Hours (estimate) |
| --- | --- |
| Unit cells, about 100 | 8 |
| Search, 15 000 evaluations at an assumed 2 s | 2 |
| Strips, 10 designs on two meshes, third mesh for two | 20 |
| Time-dependent checks, three designs | 15 |

**Time box:** 60 h of solver time or 4 million tokens. If the anchors still fail after 10 h, the topic closes as
inconclusive. A check command on stored results runs in minutes.

## Risks

- **Unsteady flow.** In the timing case the steady solver was still converging at 0.5 m/s inlet speed, but stalled at 1.0
  and 2.5 m/s (different meshes, stair-step walls). The baseline sees about 2.2 m/s (e). The gyroid may need
  time-dependent runs at several times the cost; if they do not fit, its verdict is inconclusive, not a steady guess.
- **Literature not read.** This session's network blocks the publisher and repository hosts. I have seen only search
  summaries of the two studies in your brief, the 13.6 % topology-optimisation result, and the data on printed AlSi10Mg.
  None is cited here. Without access there is no measured anchor and no sourced conductivity or roughness.
- **Roughness** is modelled as lost gap and friction, not resolved.
- **Small effect.** 5 % of R is 0.6 K at 70 W, so the hardware test needs more heat.

## Hardware stage (sketch)

Three pieces: the best printed plate or pin fin, the best nature-inspired sink, and an extruded B2. A ducted test at 200 W
turns 5 % of R into about 1.8 K, against roughly 0.2 K for matched thermocouples; flow by nozzle, pressure by differential
gauge. Measure a printed coupon's conductivity first: it is the cheapest decisive test. The code writes the STL files.

## Page: three figures

1. Resistance against mass for all five families at equal air power, with u, and the unoptimised reference marked.
2. The gain split by cause.
3. Gain against printed conductivity and roughness, showing where it vanishes.

## Decisions I need from you

1. **Hosts to allow** (owner's network setting): `utw10945.utweb.utexas.edu`, `link.springer.com`,
   `backend.orbit.dtu.dk`, `par.nsf.gov`, `pmc.ncbi.nlm.nih.gov`. Or send me a measured plate-fin data set and a
   conductivity source that you have opened.
2. The 5 % and 15 % thresholds, and whether the headline is against B1 (my proposal, with B2 beside it) or B2.
3. If compute runs short, I would drop the gyroid's time-dependent runs first. Agreed?
