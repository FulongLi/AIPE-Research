# 005 Heat path in a high-frequency transformer: design note

Step 1, fifth version, after the referee reports of topics 003 and 004. Where it differs from `PREREGISTRATION.md`, that file holds. Not a pre-registration. (e) marks planning estimates from `design/estimate.py`, a radial thermal network plus closed forms. Run so far: closed-form anchors (`results/anchors.json`) and method checks marked (c) from `checks/`, on generic shapes; no variant has been optimised or compared.

## Question

For the 10 kW, 800 V to 400 V, 100 kHz transformer AIPE already uses: **which printed heat path lowers the hot spot most once its own eddy loss is counted, by how much against the best conventional solution tuned with the same budget, and where does metal stop paying?**

## What the estimates say

1. **Potting takes most of the gain.** Winding rise in air: 57 K dry, 43 K with 3 W/mK potting; 37 K if all outer surfaces were at one temperature (e).
2. **After potting, a better filling between the windings is worth only 0.5 to 1 K (e).** The heat still has to cross the other windings, and litz conducts about 0.5 W/mK. A structure must lead heat *out of* the gaps, to air or cold plate. Such a path has about 6 K to win in air and 9 K on a cold plate with the tool's losses, and **about 4 K and 7 K** with the copper loss for spread turns (e). This is what shape can do and filler cannot.
3. **Metal must avoid the leakage field.** In both primary/secondary (P/S) gaps, 0.4 mm copper costs 13 W and 0.4 mm printed AlSi10Mg 9 W, against 35 W in total (e, fundamental only; with harmonics copper costs 20 W, and 0.1 mm foil 1.0 W instead of 0.3 W). In P-S-P the axial field vanishes inside the inner primary and outside the outer one. A first 3-D run confirms it (c): a slit copper bobbin of 0.5 or 1.0 mm at the inner null loses about 0.01 W, a 0.8 mm shell at the outer one 0.02 W. The magnetising field is not in that run.
4. **Litz is nearly isothermal along the wire** (about 150 W/mK along, 0.5 across): 0.2 K over half a core depth, about 1 K over a quarter turn (e). So a path may pick up the heat at the end turns, outside the window; where it sits along the turn becomes a parameter.

**H1.** Metal at the field nulls plus ceramic in the P/S gaps beats the best conventional solution. That printed metal in the P/S gap is worse than none is nearly certain from point 3; it is a **check**, not a hypothesis.

## Transformer

E 70/33/32, N87, 20 : 10, litz 436 and 889 x 0.1 mm, P-S-P; core 19.1 W, copper 15.9 W; air at 40 °C, 40 W/m²K. The tool's hot spot is the secondary, 103 °C.

My network gave 55 K where the tool gives 62 K; this is explained. The tool's thermal network stacks the primary turns touching (26.1 mm high), I used the full 40.4 mm (6.3 K), and it takes losses at the actual temperature (1.3 K). With both changes I get its 62.4 K; with 40.4 mm in its thermal network too it would be 56.1 K. Its leakage and litz formulas use 40.4 mm, so the tool is inconsistent with itself. Nominal here: spread turns; packed turns are a sensitivity case (plate loss at the primary 2.4 times, e).

**The tool's two copper-loss figures for the primary, 9.3 and 5.9 W, differ for the same reason.** The figure it uses takes the packed height in the proximity term, its reference value the full window. An independent strand formula gives 2.1 W of proximity loss for spread and 5.1 W for packed turns; the tool has 2.3 and 5.7 W. For spread turns I believe 5.9 W, so nominal copper loss is 12.0 W, not 15.9 W. The first figures under "What the estimates say" still use the tool's 15.9 W.

## Variants

| | Variant | Tests |
| --- | --- | --- |
| B0 | as published | reference |
| B1 | potted, 0.5 to 3 W/mK | reference |
| **B\*** | best conventional: potting + core plate + slit bent sheet, any position and thickness + flat ceramic plates on the straight sides | **the baseline** |
| S1 | printed slit metal bobbin and outer shell at the field nulls | printing against bent sheet |
| S2-0 | printed ceramic slab in the P/S gaps, led out at the ends | placement |
| S2-n | the same with 1 to 3 levels of branching, equal ceramic mass | what branching is worth |
| S3 | S1 + S2, at most 8 parameters | H1 |

- **Common to all:** potting, core, turns, current, envelope; 0.4 mm solid insulation and 8 mm along surfaces at 800 V (our assumption, no claim of conformity to a standard); slit holds one turn's voltage (40 V) and is cut after printing or at least 1.2 mm wide, since printed channels can lose 0.5 to 0.7 mm (topic 004, 10.3390/app11094304, not opened by me); P/S capacitance no higher than B0; leakage may change by at most 1.75 µH, 5 % of the converter's 35 µH, which the external inductor can absorb. Today's 0.2 mm film gives 1.9 nF, 0.7 mm alumina 1.5 nF (e).
- **Sink A, air:** 25 to 60 W/m²K. **Sink B, cold plate:** 40 °C, 2000 W/m²K under one yoke; every variant, baselines included, may also reach the plate from the end turns by potting or sheet. Sinks are never mixed.
- **Better inside or more surface:** B* and S3 are also run with fins in the free corners of the envelope, and the gain is split into the two causes. Without fins the wetted outer area is the same for all, and sink A's claim rests on those runs. With fins the result is given twice: film coefficient unchanged, and conductance growing only with the square root of area, because no air power is modelled.

## Method

- **Loss:** 2-D harmonic finite elements, odd harmonics 1 to 15, in three sections: window, end turns, and horizontal with the axial field as unknown, which contains the slit and its edge. Litz as homogenised blocks.
- **3-D check of the loss, method done (c):** GetDP, one eighth, first-order edge elements, 40 s to 150 s. For a 0.4 mm sheet in the inner P/S gap three meshes give 5.68, 5.49 and 5.42 W; the closed form gives 5.70 W for an ideal long sheet, and the straight part agrees with the independent 2-D section within 2 %. At the inner null two meshes give 0.0092 and 0.0085 W in total; the straight part is 0.0048 W against 0.0044 W in 2-D. The sheet must be meshed with hexahedra: long thin prisms gave 4.1, 6.0 and 7.1 W without converging. Every finalist with metal is rerun this way, with flanges and the magnetising field. If 2-D misses more than 30 % of the loss *and* more than 0.2 W, 3-D is used in the search.
- **Heat:** 3-D conduction with litz anisotropic along and across the wire, one eighth (sink B: one quarter), iterated with the loss.
- **Contact gaps by interface type,** fixed beforehand, each with range and filler: potting, sheet, flat ceramic, printed part. The gap at which D falls to zero is a reported result.
- **Anchors:** plate in parallel field, three-foil Dowell, strip in transverse field, heated slab and bar in an axial field (horizontal section) agree within 0.01 %; heated anisotropic box within 0.06 %. Halving the mesh must change added loss by less than 3 % and hot spot by less than 0.3 K.
- **Search:** 300 evaluations, 10 seeds, same for all optimised variants; best value against evaluations is shown and must have levelled off; if not, all variants get the same extension.
- **Frequency:** 50 to 500 kHz at fixed voltage, current, core and litz; core and litz loss recomputed at each. Reported: the frequency where metal equals no metal and equals ceramic, and the wall thickness at which it does. Also: how far off the null, and how thick, metal may be before it stops paying.
- **Tools:** scikit-fem 13.0.0, Gmsh 5.0.0, SciPy 1.18.1, GetDP 3.2.0.

## Outcomes, per sink

D = hot spot of B* minus that of the structure, own losses included. G = hot spot of B* minus the limit with an ideal conductor in all free space and the winding pack as it is. The best of each side is chosen at nominal values and **frozen**; D then comes from 500 fresh paired draws.

- **Confirmed:** median D ≥ 0.3 G and ≥ 1 K, 5th percentile above 0.
- **Refuted:** 95th percentile of D below 0.3 G or below 1 K.
- **Inconclusive:** otherwise. If nominal G is under 3 K, that sink is reported as decided by the bound and gets no further search.

D is also given at low, nominal and high pack conductivity separately, always beside the band of the absolute hot spot. Branching is worth having if it wins ≥ 0.1 G over S2-0.

## Material values

| Quantity | Value | Source |
| --- | --- | --- |
| Printed AlN | 168 and 182 W/mK; wall down to about 0.1 mm | [1], [2] |
| Printed alumina (filament process) | 21.5 W/mK | [3] |
| Printed AlSi10Mg | 168 W/mK stress-relieved, 124 as built; 23.5 and 17.4 MS/m | [4], shared with topic 004, which read its table 2 |
| Printed copper | 80 % IACS as built, 87 % heat-treated; walls below 0.3 mm unreliable | [5] |
| Litz in resin | closed form for round strands, 0.47 W/mK at 40 % copper and 0.2 W/mK resin; the fit in [6] gives 0.46 | [6] |

The pack value replaces the AIPE database's 0.8 W/mK, which is marked engineering judgement. Filled potting probably does not enter the strands, so the pack keeps its own resin; without any resin the pack would fall to about 0.06 W/mK (e). **Unsourced, entered as judged ranges and varied:** AlSi10Mg wall limit (1.0 mm nominal as in topic 004: shown to be feasible, not shown to be the limit), lithographic alumina, contact gaps, permittivities, values at 100 °C.

## Novelty

About twenty catalogue and web searches found **no** optimised comparison of printed metal and ceramic paths in a transformer with their own loss counted, against a tuned baseline. That is not proof: the nearest papers are closed to us, and I know them by title or search summary only. They cover heat extractors embedded in magnetic parts with an optimum volume (10.1109/tpel.2008.2005367), heat pipes in transformers (10.1080/09398368.2009.11463713) and AlN plates in a 200 kW transformer (10.1109/ecce53617.2023.10362391). Neither AlN paths nor printed coolers are new. If a closed paper turns out to hold the comparison, this becomes a reproduction with field-null placement and branching as the new questions.

## What this says about the tool

Model against model, no measurement. Rise over 40 °C air of the winding means and of the hottest point, same losses (37.1 W), dry transformer with the tool's paths only (`results/gate1.json`). The tool: 61.0, 62.4 and 54.6 K, core 34.6 K.

| Assumption removed, one after the other | P, S, P means, K | Hottest point, K |
| --- | --- | --- |
| none: the 3-D model with all four | 62.6, 63.9, 57.4 | 64.4 |
| winding isothermal over its height | 62.9, 67.3, 57.2 | 76.8 |
| outer primary cooled over the secondary's height, 37 instead of 26 mm | 71.7, 78.2, 69.8 | 87.7 |
| wire isothermal along its length | 72.1, 78.7, 70.4 | 88.2 |
| ferrite isothermal | 87.4, 91.6, 81.2 | 100.9 |

The tool's network also leaves out paths that exist (winding to yoke and outer legs), so 101 K is not a prediction for the real part either.

## Checking, compute, risks

I build. One checker in a fresh context gets claim, geometry and material table, not my code, and recomputes B* and the best structure with GetDP and its own finite-volume code.

Search: B1, B*, S1, S2-0, S2-n, S3 on two sinks, and B*, S3 with fins, 16 cases x 10 seeds x 300 = 48,000 evaluations. Parts timed (c): field, four harmonics, 0.4 s per section with the machine free and 1.1 s with it loaded; heat, 51,000 cells, 0.3 s and 1.2 s. With the loaded figures an evaluation takes about 5.5 s with metal and 2.4 s without, so **at most about 14 h on 4 cores**, inside the 15 h allowed. The assembled model is not timed. If it is slower, seeds go from 10 to 5 first, equally for all; variants and the baseline's share stay. Time box: 4 million tokens, report at 2. Close as inconclusive if anchors fail after two repairs.

Risks: contact gaps decide the result; loss at flanges near the window ends; a printed slit that closes; ceramic cracking is not modelled.

## Hardware and figures

Two pieces, S1 bobbin and S2 barrier, as STL. Loss: short-circuit resistance at 100 kHz with and without the part (1 W is about 5 mΩ on 85 mΩ). Heat: DC current in the windings, thermocouples in the secondary, paired difference to 0.5 K.

Figures: (1) section with leakage field and hot spot; (2) hot spot against added loss, all variants, both sinks, with bands; (3) hot spot against frequency, metal against ceramic.

## References (opened; text only, figures not examined)

1. Fabrication of High Thermal Conductivity Aluminum Nitride Ceramics via Digital Light Processing 3D Printing, *Materials*, 2024, 10.3390/ma17092010.
2. CerAMfacturing of Aluminum Nitride with High Thermal Conductivity via Lithography-Based Ceramic Vat Photopolymerization (CerAM VPP), *Ceramics*, 2023, 10.3390/ceramics6010024.
3. Fused Filament Fabrication of Alumina/Polymer Filaments for Obtaining Ceramic Parts after Debinding and Sintering Processes, *Materials*, 2022, 10.3390/ma15207399.
4. Unravelling the multi-scale structure–property relationship of laser powder bed fusion processed and heat-treated AlSi10Mg, *Scientific Reports*, 2021, 10.1038/s41598-021-85047-2.
5. On the Fabrication of High-Performance Additively Manufactured Copper Winding Using Laser Powder Bed Fusion, *Materials*, 2023, 10.3390/ma16134694.
6. Prediction of Thermal Conductivity of Litz Winding by Least Square Method and GA-BP Neural Network Based on Numerical Simulations, *Energies*, 2023, 10.3390/en16217295.
