# 005 Heat path in a high-frequency transformer: design note

Step 1, second version, for criticism. Not a pre-registration. Numbers marked (e) are planning estimates from `design/estimate.py` (one second). Only the closed-form anchors have been run (`results/anchors.json`).

## Question

For the 10 kW, 800 V to 400 V, 100 kHz transformer AIPE already uses: **which added heat-path structure lowers the hot spot most once its own eddy loss is counted, by how much against potting, rolled foil and a core plate optimised with the same budget, and up to which frequency does metal pay?**

Two estimates sharpen the question as proposed:

1. **Potting takes most of the gain.** The dry winding is about 55 K above air. With all outer surfaces at one temperature (no internal resistance) it would be 37 K: no internal structure can beat that on the same surface. Potting at 1 W/mK reaches 44 K. That leaves **about 7 K** (e; 5 to 13 K for a winding-pack conductivity of 1.5 to 0.3 W/mK). In air the lever is the outer surface. With a cold plate on one yoke at least 11 K is in play (e; the core is taken as isothermal, which hides its own gradient). Both sinks are studied and never mixed, and any added surface is granted to the baselines too.
2. **Printed metal must sit where the leakage field is zero.** The field at each primary/secondary (P/S) interface is about 4.5 kA/m peak. Copper there, in both gaps: 0.1 mm costs 0.3 W, 0.4 mm (assumed typical printed wall) 13 W, against 35 W in total. The first is rolled foil, not printing. In P-S-P the field vanishes inside the inner primary and outside the outer one; there a thick printed wall should be almost free. At the field maximum, ceramic: 0.7 mm of alumina has a *lower* parallel-plate capacitance (1.5 nF) than today's 0.2 mm film (1.9 nF).

**Hypotheses.** H1: metal at the field nulls plus ceramic at the field maxima beats the best baseline. H2: printed metal in the P/S gap is worse than no metal at 100 kHz.

## Transformer and hot spot

E 70/33/32, N87, 20 : 10, litz 436 and 889 x 0.1 mm, P-S-P; core 19.1 W, copper 15.9 W, 0.146 T, forced air 40 W/m²K at 40 °C ([AIPE-Workflows](https://github.com/AIPE-Labs/AIPE-Workflows) `df09ed6`, `examples/dab-10kw/results-linux`). The tool puts the hot spot in the secondary (103 °C); the core is at 77 °C.

**My first network gave 55 K where the tool gives 62 K; this is explained.** 1.3 K is the loss taken at the actual instead of the design temperature. The other 6.3 K is winding height: the tool's thermal network stacks the ten primary turns touching, 26.1 mm high, while I used the full 40.4 mm. With both changes my network gives the tool's 62.4 K at mid-build. The tool is not consistent with itself here: its leakage and litz-proximity formulas use the full 40.4 mm. That is an inconsistency to report, not a proven error, since a winder can do either.

It matters for this topic: packed turns raise the field at the primary from 4.5 to 6.9 kA/m, and plate loss there 2.4 times (e). **Nominal: turns spread over the window; packed turns are a sensitivity case.**

## Structures and baselines

| | Variant | Free parameters |
| --- | --- | --- |
| B0 | as published, dry | none |
| B1 | potted | conductivity 0.5 to 3 W/mK, fill region |
| B2 | B1 + plate on the core | plate thickness, coverage |
| B3 | B1 + slit rolled foil (0.05 to 0.2 mm) in the P/S gaps | thickness, position, overhang |
| S1 | printed metal bobbin and outer shell at the field nulls, slit so no turn closes | wall, slit, flange, overhang |
| S2 | printed ceramic barrier in the P/S gaps with 0 to 3 levels of branching towards core and end turns (alumina, AlN) | thickness, levels, branch count, width ratio, length ratio |
| S3 | S1 + S2 | the union, at most 8 |

**What branching is worth.** S2 with zero levels is a plain slab. It gets its own optimisation with the same budget, and is compared with 1, 2 and 3 levels at equal ceramic mass. The page states the difference, including if it is none.

**Better inside or more surface.** Every variant is run with the published outer surface, and again with fins in the free corners of the envelope (beside the end turns, between leg and winding). Fin material and limits are the same for all. Each gain is split into the two causes, averaged over the order in which they are added.

No density-based optimisation. Structures also keep B1's potting.

**Common constraints.** Same core, turns, current and outer envelope. Barrier and surface distance: 0.4 mm solid, 8 mm along surfaces, 800 V working voltage; these are our assumptions, not a claim of conformity to a standard. The slit must hold one turn's voltage (40 V). P/S capacitance no higher than B0; capacitance to the core is reported. Leakage change is reported.

**Planning material values, not yet sourced:** printed alumina 25 W/mK, printed AlN 150, printed aluminium alloy 150, copper 380 at 100 °C; smallest wall 0.4 mm metal, 0.5 mm ceramic.

## Method

- **Loss:** 2-D harmonic eddy-current finite elements, harmonics 1 to 7, at least three elements per skin depth, in three sections: vertical inside the window, vertical through the end turns, and **horizontal, with the axial field as unknown**. The last one contains the slit and its edge field, which the vertical sections cannot show. Litz as homogenised blocks with the published loss. Core loss from the topic 001 table. Loss and temperature iterated together.
- **Heat:** 3-D conduction on one eighth of the transformer, surface coefficient plus radiation. **Sink A:** air, 25 to 60 W/m²K, nominal 40. **Sink B:** one yoke face on a 40 °C cold plate through 2000 W/m²K.
- **3-D check:** harmonic GetDP on the best metal variant, for slit and end effects that 2-D cannot see.
- **Anchors.** Done, all within 0.01 % of the closed form: plate in a parallel field, Dowell for three foils, thin strip in a transverse field, heated slab behind a second layer. The tool's temperature is reproduced as above. Still open: the horizontal section and 3-D conduction. Halving the mesh must change the added loss by less than 3 % and the hot spot by less than 0.3 K.
- **Tools:** scikit-fem 13.0.0, Gmsh 5.0.0, SciPy 1.18.1, GetDP 3.2.0; all install here.
- **Budget:** 200 evaluations and 10 seeds for each optimised variant, B1 to B3 included; median and range reported.
- **Band:** 500 paired draws over surface coefficient, pack conductivity (0.3 to 1.5 W/mK, an engineering judgement and probably the largest term), contact gaps, material values, core loss (topic 001) and copper loss. Baseline and structure share each draw, so D has a narrower band than either hot spot; the page always shows both bands side by side. The tool's own two copper-loss methods differ: 9.3 W against 5.9 W for the primary.

## Outcomes

For each sink, G is the best baseline's hot spot minus the floor for the same surface (all internal conductivities infinite): what an ideal structure could win. D is the best baseline's hot spot minus the structure's, both with their own loss. g = D / G.

- **Confirmed:** median g at least 0.3, 5th percentile of D above 0, and median D at least 1 K (twice the 0.5 K a paired thermocouple test resolves).
- **Refuted:** 95th percentile of g below 0.3, or 95th percentile of D below 1 K.
- **Inconclusive:** anything else.

This asks for about 2 K in air and at least 3 K on the cold plate (e). Branching counts as worth having if it wins at least 0.1 G over the slab of equal mass, by the same rule. H2 is confirmed if the 0.4 mm copper sheet raises the hot spot over B1 in at least 95 % of draws. "Stops paying" is the frequency, 50 to 500 kHz at fixed voltage and current, where the metal variant's hot spot equals that of (a) the same variant without metal and (b) the best ceramic. A refutation in air with confirmation on the cold plate is a useful outcome.

## Who checks

I build. One checker in a fresh context gets the claim, geometry and material table, not my code. It uses GetDP for the field and its own finite-volume code for heat, and checks added loss, hot spot and D for the best baseline and best structure.

## Inputs and rights

AIPE repositories (MIT): Workflows `df09ed6`, Magnetics-Design `6dcc848`, Magnetics-Database `59bd613`. Core loss: Princeton MagNet, as in topic 001. Printed-material values: open-access papers. **Blocked:** this session's network refuses `www.ncbi.nlm.nih.gov`, `www.mdpi.com`, `patents.google.com` and `api.crossref.org`, so I have opened no paper and cite none. No unsourced material value enters the pre-registration. **Novelty comes first.** Search summaries indicate that AlN in place of aluminium cooling bars, printed heat sinks between core and winding, and printed alumina transformer coolers exist already. If an optimised comparison with loss counted also exists, this topic becomes a **reproduction** of it on our transformer, with the field-null placement and the branching test as the only new questions.

## Compute, time box, risks

Timed on this machine: 2-D harmonic, 104,000 unknowns, 1.7 s; 3-D conduction, 69,000 unknowns, 4.4 s; 358,000 unknowns, 33 s, mostly assembly. The search is 7 optimised variants (B1 to B3, slab, S1 to S3) x 2 surfaces x 2 sinks x 10 seeds x 200 = 56,000 evaluations: **about 12 h on 4 cores if a coarse evaluation takes 3 s**, which is assumed and will be timed before pre-registration. Finalists are rerun on fine meshes. 3-D GetDP is not timed.

Time box: 4 million tokens, report at 2. Close as inconclusive if the anchors fail after two repairs or the band on D stays wider than G.

Risks: the pack conductivity swamps D; 2-D misses end-turn loss; contact gaps between printed part and litz decide the result; cracking of ceramic is not modelled.

## Hardware and figures

**Pieces:** the slit metal bobbin (S1) and the ceramic barrier (S2), as STL written by the code. **Loss:** short-circuit resistance at 100 kHz with and without the part; 1 W is about 5 mΩ on roughly 85 mΩ, resolvable with an impedance analyser. **Heat:** a known DC current in the windings, thermocouples in the secondary, paired difference to 0.5 K. Bands and criteria follow from the results.

**Figures:** (1) section with leakage field and hot spot; (2) hot spot against added loss for all variants, with bands, both sinks; (3) hot spot against frequency, metal against ceramic.

## Settled and open

Settled with the planning session: both sinks; few parameters instead of density-based optimisation; no pre-registration before its word. Open: access to the papers; the referee comments of topics 003 and 004.

Not checked: every item marked (e), every planning value, and everything taken from search summaries.
