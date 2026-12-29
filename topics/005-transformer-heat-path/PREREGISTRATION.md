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

**2026-12-29, before any variant was optimised or its temperature computed.** Requested by the planning session, whose message crossed
with the commit of this file. Where these entries differ from the text above, they hold.

1. **Interface layer: one range for all.** 0.15 mm nominal, band 0.05 to 0.40 mm (J), for printed parts, bent sheet and flat ceramic
   alike. It replaces 0.20 mm for printed parts and 0.10 mm for the others, which put printing at a disadvantage without a
   source. Each kind of part has its own layer, drawn independently. Shown both ways, without verdict: printed part closer (0.05 to
   0.15 mm, the litz being wound on it) and looser (0.15 to 0.40 mm), the others unchanged. If H1 changes between the two, the
   page says so beside the verdict.

2. **Metal at the null under real currents.** "Costs almost nothing" is stated as a result only after 3-D runs of frozen S1 with flanges
   and with primary and secondary current as separate phasors, so that phase shift and magnetising current are in. The core is
   driven at 0.146 T. Harmonics 1, 3 and 5 are solved, the rest scaled from 2-D. Points: 10 kW, and the low-power point of topic 002
   with the largest ratio of magnetising to load current. "Almost nothing" means at most 0.3 W in total, about 1 % of the transformer's
   loss; otherwise the value is stated without the phrase.

3. **Split of the gain,** per sink, as a chain that adds up exactly:

   | Share | From | To |
   | --- | --- | --- |
   | better filling | B0 | B1 |
   | placement with conventional parts | B1 | B* |
   | **what only printing can do** | B* | S3 |
   | more surface | S3 | S3 with fins |

   The third share is D and carries the verdict. Because the order matters for surface, B* with fins is shown beside it; this replaces the
   averaging over the order. Each share is given with its band from the paired draws.

4. **Frequency sweep as a registered result,** "the model predicts", with a band from 100 of the paired draws. Sheet of 0.1, 0.4 and 1.0 mm
   copper and 1.0 mm printed aluminium, once in both P/S gaps and once at the inner null, all else as in B1 with its best compound, 75 to
   400 kHz, per sink. Reported for each of the eight cases: the highest frequency at which the hot spot is lower with the metal than
   without; or "pays up to 400 kHz", or "does not pay at 75 kHz". This is added to step 7, not in its place.

5. **Headlines, written beforehand.** x, y and the bands come from the results; the words do not change.

   | Outcome | Air | Cold plate |
   | --- | --- | --- |
   | Confirmed gain | "In air a printed heat path lowers the model's hot spot by x K beyond the best conventional solution." | "On a cold plate a printed heat path lowers the model's hot spot by x K beyond the best conventional solution." |
   | No gain | "In air, potting with bent sheet and flat ceramic does as well as a printed heat path." | "On a cold plate, potting with bent sheet and flat ceramic does as well as a printed heat path." |
   | Inconclusive | "In air the calculation cannot tell a printed heat path from the best conventional solution." | "On a cold plate the calculation cannot tell a printed heat path from the best conventional solution." |
   | Undetermined | "In air the answer depends on y, which nobody has measured for this part." | "On a cold plate the answer depends on y, which nobody has measured for this part." |
   | Decided by the bound | "In air nothing placed inside this transformer can win more than x K." | "On a cold plate nothing placed inside this transformer can win more than x K." |

   Branching, same rule per sink: "Branching wins x K over a plain slab of equal mass" / "A plain slab does as well as a branched one of equal
   mass" / "The calculation cannot tell a branched path from a plain slab".

   If "nobody has measured" cannot be supported by the search, it reads "for which we found no measurement".

**2026-12-29, second entry, before any run of the assembled model.** Agreed with the planning session.

6. Every headline that rests on a ceramic part names the material (AlN) and is followed by one sentence with the result for alumina.
7. Figure 1 shows the step from the dry B0 to B* in kelvin beside D.
8. **How the model represents the parts** (needed to run, not specified above). Window and end turns are one body in the coordinates distance
   from the leg, length along the turn, height; the core is a second body; thin layers are cells of their own. Coverage below 1 is taken as
   part and compound side by side, because the litz spreads heat along the turn. Branches are ribs on a 0.5 mm barrier slab, widest where they
   leave the winding and dividing towards mid-height; the ribbed layer is homogenised by its solid share. Sheet and printed metal are copper; printed
   aluminium enters the sweep. In B every variant except B1 has an aluminium block under the end turns, behind 0.4 mm film; B1 has
   compound there. The bent sheet may bend over the end of the winding, as the printed flange does.

**2026-12-29, third entry, after gates G1 to G4 and before the search.** Disclosed: the first temperatures of B1 are now known.

9. **G1 needed both repairs.** The first run gave 101 K against 62 K. The tool treats core, wire and winding height as isothermal and cools the
   outer primary over the secondary's height; with all four assumptions the 3-D model is within 2.9 K of the tool in every winding.
   Each assumption's effect is in `results/gate1.json`. The largest is the isothermal core: the centre leg is in fact among the
   hottest parts. The planning estimates of what is in play were therefore too low.
10. **G2** failed on its first test designs because they did not fit the window; it is judged on designs that fit.
11. **Core plate for all.** B* may use a core plate, so S1, S2-0 and S3 may too (S2-n takes that of S2-0). Otherwise D would not be what only printing
   can do. Parameters: S1 8, S2-0 7, S2-n 8, S3 the 8 most influential of 13, per sink.
12. **Fit.** If the parts of a design do not fit the radial build, they are shrunk by one common factor towards their smallest
    thickness; what still does not fit is penalised. The same rule for all variants.
13. **Interface draws** change the conductance of the drawn 0.15 mm layer, not the geometry.
14. **Horizontal section:** the slit's end effect enters as the closed-form ratio of a finite to an endless bar in an axial field, which the anchor
    confirmed, instead of a third mesh.
15. **Bobbin wall.** With the 1.3 mm plastic bobbin a sheet in the P/S gaps, with its films, never fits, which would close half of B*'s
    choices. The wall may therefore shrink to 0.5 mm (J) before anything else is shrunk, for every variant.

**2026-12-29, fourth entry, during the first search stage and before any freeze.** Known at this point: best B1 in air, 81.8 °C. No other search
result has been looked at. Points 16 and 17 were asked for by the planning session.

16. **Resolved check of branching.** For each sink one 3-D heat run of frozen S2-n with every rib resolved along the turn, at least two cells
    per rib, and one of its S2-0 on the same grid. The narrowest rib is 0.5 mm wide, which with the solid shares fixes the spacing. If D_b differs
    from the homogenised value by more than 0.1 G, H2 is "undetermined" for that sink.
17. **Cooling the centre leg.** The core plate of B* lies on the outer faces of both yokes and both outer legs, in both sinks. The leg itself has no free
    face: its sides carry the winding, and the core has no gap in which a plate could sit. The conventional way to it is the bent sheet at
    the inner null, which lies along the leg and is among B*'s choices.
18. Levels are given in °C, differences in K, and D in kelvin whatever the verdict.
