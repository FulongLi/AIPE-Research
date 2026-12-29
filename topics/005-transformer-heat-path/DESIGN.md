# 005 Heat path in a high-frequency transformer: design note

Step 1, third version, after two referee rounds. Not a pre-registration. (e) marks planning estimates from `design/estimate.py`, a radial thermal network plus closed forms. Only the closed-form anchors have been run (`results/anchors.json`).

## Question

For the 10 kW, 800 V to 400 V, 100 kHz transformer AIPE already uses: **which printed heat path lowers the hot spot most once its own eddy loss is counted, by how much against the best conventional solution tuned with the same budget, and where does metal stop paying?**

## What the estimates say

1. **Potting takes most of the gain.** Winding rise in air: 57 K dry, 43 K with 3 W/mK potting; 37 K if all outer surfaces were at one temperature (e).
2. **After potting, a better filling between the windings is worth only 0.5 to 1 K (e).** The heat still has to cross the other windings, and litz conducts about 0.5 W/mK. A structure must lead heat *out of* the gaps, to air or cold plate. Such a path has about 6 K to win in air and 9 K on a cold plate (e). This is what shape can do and filler cannot.
3. **Metal must avoid the leakage field.** In both primary/secondary (P/S) gaps, 0.4 mm copper costs 13 W and 0.4 mm printed AlSi10Mg 9 W, against 35 W in total (e). In P-S-P the axial field vanishes inside the inner primary and outside the outer one. There metal should be cheap, except where the field turns: window ends and end turns.

**H1.** Metal at the field nulls plus ceramic in the P/S gaps beats the best conventional solution. That printed metal in the P/S gap is worse than none is nearly certain from point 3; it is a **check**, not a hypothesis.

## Transformer

E 70/33/32, N87, 20 : 10, litz 436 and 889 x 0.1 mm, P-S-P; core 19.1 W, copper 15.9 W; air at 40 °C, 40 W/m²K. The tool's hot spot is the secondary, 103 °C.

My network gave 55 K where the tool gives 62 K; this is explained. The tool's thermal network stacks the primary turns touching (26.1 mm high), I used the full 40.4 mm (6.3 K), and it takes losses at the actual temperature (1.3 K). With both changes I get its 62.4 K. Its leakage and litz formulas use 40.4 mm, so the tool is inconsistent with itself. Nominal here: spread turns; packed turns are a sensitivity case (plate loss at the primary 2.4 times, e).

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

- **Common to all:** potting, core, turns, current, envelope; 0.4 mm solid insulation and 8 mm along surfaces at 800 V (our assumption, no claim of conformity to a standard); slit holds one turn's voltage (40 V); P/S capacitance no higher than B0. Today's 0.2 mm film gives 1.9 nF, 0.7 mm alumina 1.5 nF (e).
- **Sink A, air:** 25 to 60 W/m²K. **Sink B, cold plate:** 40 °C, 2000 W/m²K under one yoke; every variant, baselines included, may also reach the plate from the end turns by potting or sheet. Sinks are never mixed.
- **Better inside or more surface:** B* and S3 are also run with fins in the free corners of the envelope, and the gain is split into the two causes.

## Method

- **Loss:** 2-D harmonic finite elements, harmonics 1 to 7, in three sections: window, end turns, and horizontal with the axial field as unknown, which contains the slit and its edge. Litz as homogenised blocks.
- **3-D first:** one harmonic GetDP run on a generic S1 *before* the optimisation, to bound what the 2-D sections miss through normal field components. If 2-D misses more than 30 % of the added loss, it is corrected or S1 is optimised in 3-D with fewer parameters.
- **Heat:** 3-D conduction, one eighth (sink B: one quarter), iterated with the loss.
- **Contact gaps by interface type,** fixed beforehand: potting, sheet, rigid printed part. The gap at which D falls to zero is a reported result.
- **Anchors:** plate in parallel field, three-foil Dowell, strip in transverse field and heated slab agree within 0.01 %. Open: horizontal section, 3-D conduction. Halving the mesh must change added loss by less than 3 % and hot spot by less than 0.3 K.
- **Search:** 300 evaluations, 10 seeds, same for all optimised variants; best value against evaluations is shown and must have levelled off for B* and S3.
- **Frequency:** 50 to 500 kHz at fixed voltage, current, core and litz; core and litz loss recomputed at each. Reported: the frequency where metal equals no metal and equals ceramic, and the wall thickness at which it does.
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
| Printed AlSi10Mg | 168 W/mK stress-relieved, 124 as built, from electrical conductivity | [4], shared with topic 004 |
| Printed copper | 80 % IACS as built, 87 % heat-treated; walls below 0.3 mm unreliable | [5] |
| Litz in resin | closed form for round strands, 0.47 W/mK at 40 % copper and 0.2 W/mK resin; the fit in [6] gives 0.46 | [6] |

The pack value replaces the AIPE database's 0.8 W/mK, which is marked engineering judgement. Filled potting probably does not enter the strands, so the pack keeps its own resin; without any resin the pack would fall to about 0.06 W/mK (e). **Unsourced, therefore not ready for pre-registration:** AlSi10Mg wall limit (0.8 mm, topic 004's assumption), electrical conductivity of AlSi10Mg (back-calculated), lithographic alumina, contact gaps, permittivities, values at 100 °C.

## Novelty

About twenty catalogue and web searches found **no** optimised comparison of printed metal and ceramic paths in a transformer with their own loss counted, against a tuned baseline. That is not proof: the nearest papers are closed to us, and I know them by title or search summary only. They cover heat extractors embedded in magnetic parts with an optimum volume (10.1109/tpel.2008.2005367), heat pipes in transformers (10.1080/09398368.2009.11463713) and AlN plates in a 200 kW transformer (10.1109/ecce53617.2023.10362391). Neither AlN paths nor printed coolers are new. If a closed paper turns out to hold the comparison, this becomes a reproduction with field-null placement and branching as the new questions.

## Checking, compute, risks

I build. One checker in a fresh context gets claim, geometry and material table, not my code, and recomputes B* and the best structure with GetDP and its own finite-volume code.

Search: B1, B*, S1, S2-0, S2-n, S3 on two sinks, and B*, S3 with fins, 16 cases x 10 seeds x 300 = 48,000 evaluations, about 10 h on 4 cores **if** a coarse one takes 3 s (not yet timed). Time box: 4 million tokens, report at 2. Close as inconclusive if anchors fail after two repairs.

Risks: contact gaps decide the result; 3-D loss at the end turns; ceramic cracking is not modelled.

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
