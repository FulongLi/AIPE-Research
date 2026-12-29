# Pre-registration: 005 Heat path in a high-frequency transformer

Committed before any variant has been optimised or compared. Later changes go under "Deviations" with a date; the text above
them is not rewritten. Reasons and references [1] to [6] are in `DESIGN.md`.

## Known when this was written

- Planning estimates: `design/estimate.py`, `design/harmonics.py`. In play over the best potting: about 4 K in air, 7 K on the
  cold plate, by a radial network that takes the core as isothermal. The thresholds were set knowing these.
- Closed-form anchors (`results/anchors.json`, `results/coarse_time.txt`): passed.
- Generic 3-D field runs (`results/method_checks_3d.json`): at 100 kHz fundamental, without magnetising field or flanges, a
  0.5 mm slit copper bobbin at the inner field null loses 0.009 W, a 0.8 mm shell at the outer null 0.023 W, one 0.4 mm sheet in
  a P/S gap 5.4 W. So **we expect metal at the nulls to be almost free**; that is not a finding to be confirmed here.
- No temperature of any variant has been computed in 2-D or 3-D.

## Questions

1. Does the best printed heat path lower the hot spot against the best conventional solution, its own loss counted?
2. Is branching of a ceramic path worth anything against a plain slab of equal ceramic mass?
3. How thick may metal be, how far off the field null, and up to which frequency, before it stops paying?

**H1.** Yes, on the cold plate. **H2.** No. We state no hypothesis for air.
Check, not a hypothesis: 0.4 mm copper in both P/S gaps raises the hot spot over potting alone.

## Transformer and excitation

E 70/33/32, N87, 20 : 10, P-S-P, litz 436 and 889 x 0.1 mm, geometry and current spectra from AIPE-Workflows `df09ed6`.
Nominal point 10 kW, 800 V to 400 V, 100 kHz, 0.146 T. Turns spread over the 40.4 mm window.

- **Copper loss** 5.9 W primary, 6.1 W secondary at 100 °C. The tool uses 9.3 and 6.6 W because it takes the packed winding
  height for the proximity term; for spread turns its own reference value (5.9 W) is consistent, and an independent formula
  agrees (`design/harmonics.py`: proximity 2.1 against 2.3 W). Ohmic part scaled with copper resistivity, proximity part inversely.
- **Core loss** from topic 001's table at the core's temperature: 33.9, 25.0, 20.4, 18.2 W at 25, 50, 70, 90 °C, linear between,
  held above 90 °C. A cooler core loses more; this is kept.
- **Added loss** of every metal part: odd harmonics 1 to 15 (for 0.1 mm sheet the fundamental is only 28 % of the loss).
- **Sensitivity, no verdict:** packed turns with the tool's 9.3 and 6.6 W.

## Sinks and surfaces

- **A, air:** 40 °C, 40 W/m²K, emissivity 0.9, on all outer surfaces.
- **B, cold plate:** 40 °C, 2000 W/m²K under one yoke face; air as in A elsewhere. Every variant may also reach the plate from the
  end turns.
- Sinks are never mixed. In all verdict runs the wetted outer area is that of B1. With fins in the free corners of the envelope
  (box 70.5 x 66.4 x 57 mm), B* and S3 are run again without verdict, twice: film coefficient unchanged, and conductance growing
  with the square root of area. The gain is split into "better inside" and "more surface", averaged over the order.

## Variants

Free parameters in brackets, at most 8. All are potted; compound conductivity free, 0.5 to 3 W/mK.

| | Variant |
| --- | --- |
| **B0** | as published, dry: reference only |
| **B1** | potted (1) |
| **B\*** | **the baseline:** potting, core plate, bent slit sheet, flat ceramic plates on the straight sides (compound; core plate thickness; sheet thickness, position, overhang; ceramic thickness, overhang; share of end turn covered: 8) |
| **S1** | printed slit metal bobbin and outer shell at the nulls (compound; two walls; two overhangs; flange; coverage: 7) |
| **S2-0** | printed ceramic slab in the P/S gaps, led out at the ends (compound; thickness; overhang; place and extent along the turn; foot thickness: 6) |
| **S2-n** | the same with 1 to 3 levels of branching (S2-0's compound, overhang, place, extent; levels; branches per level; width ratio; length ratio: 8), ceramic mass equal to the optimised S2-0 within 1 % |
| **S3** | S1 + S2-0 or S2-n (the 8 parameters are the most influential of both, chosen by a one-at-a-time scan at nominal and committed before the search) |

Any thickness may go to zero, so that B* contains B1 and S3 contains S1 and S2.

**Constraints for all.** Radial build at most 12.5 mm. Barrier between P and S: 0.4 mm film or at least 0.5 mm ceramic; metal has
0.4 mm film on each side; 8 mm along surfaces; 800 V working voltage. These are our assumptions, not a claim of conformity. Slit at
least 1.2 mm, holds 40 V. P/S capacitance no higher than B0 in the same model. Leakage change at most 1.75 µH. Core below 110 °C.

## Values

*S*: from an opened source. *J*: our judgement, no source found or opened. Bands are uniform.

| Quantity | Nominal | Band | |
| --- | --- | --- | --- |
| AlN, printed and flat | 175 W/mK | 168 to 182 | S [1], [2] |
| Alumina (reported beside AlN, no verdict) | 21.5 W/mK | 20 to 30 | S [3]; upper end J |
| Printed AlSi10Mg, stress-relieved | 168 W/mK, 23.5 MS/m | ± 5 % | S [4]; as built 124, 17.4 as sensitivity |
| Printed copper, heat-treated | 87 % IACS, 349 W/mK | 80 to 87 % | S [5]; heat conductivity scaled with it |
| Bent sheet: copper or aluminium | 100 % IACS, 401 W/mK; 61 % IACS, 237 W/mK | none | handbook, J until opened |
| Smallest printed wall: aluminium, copper, ceramic | 1.0, 0.5, 0.5 mm | aluminium also 0.5 and 0.8 | 1.0 shown feasible (10.3390/jmmp10110490, opened), S [5], J |
| Sheet thickness | 0.05 to 2 mm | | J |
| Winding pack across the wire | 0.47 W/mK | 0.35 to 0.90 | S [6] with closed form; band J |
| Winding pack along the wire | 154 W/mK | ± 15 % | copper fill 0.40 |
| Ferrite | 4 W/mK | 3.5 to 5 | AIPE database; band J |
| Film, bobbin | 0.12, 0.3 W/mK | ± 30 % | AIPE database; band J |
| Interface layer, filled with compound: sheet, flat ceramic | 0.10 mm | 0.05 to 0.15 | J |
| Interface layer: printed part | 0.20 mm | 0.10 to 0.40 | J |
| Film coefficient A; cold plate B | 40; 2000 W/m²K | 25 to 60; 1000 to 4000 | J |
| Core loss | table | ± 20 % | topic 001's assumed transfer |
| Copper loss | 12.0 W | ± 15 % | J |
| Relative permittivity: film, compound, alumina and AlN | 3.5, 4, 9 | ± 15 % | J |

Properties are taken at room temperature except copper's resistivity. The slit's limit rests on channel losses read by topic 004.
A source found before the search replaces a J value by a dated entry.

## Method

1. **Field:** harmonic finite elements (scikit-fem 13.0.0) in three sections: window, end turns, horizontal through the slit.
   Conductor currents constrained; magnetising ampere-turns included.
2. **Heat:** 3-D finite volumes with anisotropic litz, one eighth (A) or one quarter (B), iterated with the loss to 0.05 K.
3. **Search:** differential evolution on the nominal hot spot with penalties for the constraints; 300 evaluations and seeds 1 to
   10 for **every** variant and sink, B1 included. If the median best of any variant still improves by more than 0.02 G over the last
   100 evaluations, all are extended by 100, at most to 600.
4. **Freeze:** the best design of each variant and sink at nominal values is committed before step 5. Nothing is re-optimised after.
5. **Verdict:** 500 fresh paired draws from the bands, seed 5. One draw applies to all variants. Fine mesh for the nominal case;
   the difference between fine and search mesh is added to every draw.
6. **3-D field check:** GetDP 3.2.0, hexahedra in the sheets, at least three layers, two meshes, for B*, S1 and S3 of each sink, with
   flanges and magnetising field. The 3-D loss replaces the 2-D loss in the verdict. If it differs by more than 30 % and 0.2 W,
   the search for that variant and for B* is repeated once with the ratio as a correction.
7. **Question 3:** frozen S1, S3 and B* from 75 to 400 kHz at fixed voltage and current (0.195 to 0.037 T), core and litz loss
   recomputed; wall thickness 0.1 to 2 mm; position from the null to the P/S gap. Reported: where metal equals no metal, and where it
   equals ceramic. "The model predicts"; no verdict.

**Hot spot:** hottest point of windings and core. Also reported: total and added loss, mass of added parts, capacitance to the
other winding and to the core, leakage.

## Gates, before the search

| | Pass | If not |
| --- | --- | --- |
| G0 closed forms | 2 % | done |
| G1 the 3-D heat model with the tool's assumptions (packed turns, its losses and conductivities) | within 4 K of the tool's 62.4 K, difference explained | two repairs, then stop |
| G2 halving the mesh, on B* and S3 with mid-range parameters | hot spot 0.3 K, added loss 3 % or 0.05 W | refine |
| G3 time of the assembled evaluation | the search fits into 15 h on 4 cores | seeds from 10 to 5, for all variants alike |
| G4 G with B1's best compound | at least 3 K | that sink is "decided by the bound"; no search, no H1 verdict |

## Outcomes, per sink

G = hot spot of B* minus the hot spot with an ideal conductor in all free space, pack and core as they are. D = hot spot of B* minus that
of S3. D_b = hot spot of S2-0 minus that of S2-n.

| | H1, from D | H2, from D_b |
| --- | --- | --- |
| **Confirmed gain** | median ≥ 0.3 G and ≥ 1 K, and 5th percentile above 0 | median ≥ 0.1 G and 5th percentile above 0 |
| **No gain** | 95th percentile below 0.3 G or below 1 K | 95th percentile below 0.1 G |
| **Inconclusive** | otherwise | otherwise |

- That makes four verdicts; all are published with this count.
- H1 is supported by a confirmed gain on sink B. H2 is supported by no gain on both sinks.
- **Judged ranges:** each verdict is repeated with all J bands halved and doubled about their nominal (kept physical). If it changes,
  it is reported as "undetermined, depends on judged ranges", with the range that decides it.
- D is shown at pack conductivity 0.35, 0.47 and 0.90 W/mK, and always beside the band of the absolute hot spot.
- Reported without verdict: S1 and S2-0 against B*; the interface layer at which D reaches zero.

## What the page may say, written beforehand

- Confirmed gain: "The model predicts that the printed path lowers the hot spot by x K (band) against the best conventional
  solution on this sink."
- No gain: "Potting with bent sheet and flat ceramic does as well as the printed path on this sink."
- Decided by the bound: "Nothing placed inside this transformer can win more than x K on this sink."
- No gain from branching: "At equal mass a plain slab does as well as a branched one."
- Never: "validated", or a gain stated without its sink.

## Data, baseline, checker

No data set is fitted, so none is held out; the checker's numbers are compared once. The baseline B* gets the same evaluations,
seeds, extension and corrections as every structure.

A fresh context gets this file, the frozen geometry and the claims, not `src/`, `checks/` or `design/`. It writes its own field input for
GetDP and its own heat code, and recomputes B*, S3, S2-0 and S2-n on both sinks at nominal values, and D for ten draws. It also spends
300 evaluations of its own optimiser on beating B*. Agreement: hot spot within 2 K, D within 0.5 K or 0.1 G, added loss within 10 % or
0.1 W. A baseline better by more than 0.5 K replaces mine as a dated deviation, and the verdicts are redone.

## Limits

Calculation only. One transformer, one operating point for the verdicts, steady state. Air as a coefficient, not a flow. Litz
homogenised; terminals, thermal stress, ceramic cracking, partial discharge and ageing left out. Metal and ceramic parts are assumed
free of voids.

## What would change the conclusion

A measured pack conductivity or interface layer outside the bands; a published comparison of this kind, which would make the topic a
reproduction; a converter whose magnetising or unbalanced field moves the nulls.

**Time box:** 4 million tokens, report at 2; 15 h of search.

## Deviations

None.
