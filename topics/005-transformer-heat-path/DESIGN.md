# 005 Heat path in a high-frequency transformer: design note

Step 1, for discussion. No result exists; the numbers below are planning estimates from `design/estimate.py` (one second) and move no threshold later without a dated entry.

## Question

For the 10 kW, 800 V to 400 V, 100 kHz transformer AIPE already uses: **which added heat-path structure lowers the hot spot most once its own eddy loss is counted, by how much against potting, rolled foil and a core plate optimised with the same budget, and up to which frequency does metal pay?**

Two estimates sharpen the question as proposed:

1. **Potting takes most of the gain.** The dry winding is about 55 K above air. With all outer surfaces at one temperature (no internal resistance) it would be 37 K: no internal structure can beat that on the same surface. Potting at 1 W/mK reaches 44 K. That leaves **about 7 K** (5 to 13 K for a winding-pack conductivity of 1.5 to 0.3 W/mK). So the topic needs a second sink where internal resistance dominates, and any added surface must be granted to the baselines too.
2. **Printed metal must sit where the leakage field is zero.** The field at each primary/secondary (P/S) interface is about 4.5 kA/m peak. Copper there, in both gaps: 0.1 mm costs 0.3 W, 0.4 mm (assumed typical printed wall) 13 W, against 35 W in total. The first is rolled foil, not printing. In P-S-P the field vanishes inside the inner primary and outside the outer one; there a thick printed wall should be almost free. At the field maximum, ceramic: 0.7 mm of alumina has a *lower* parallel-plate capacitance (1.5 nF) than today's 0.2 mm film (1.9 nF).

**Hypotheses.** H1: metal at the field nulls plus ceramic at the field maxima beats the best baseline. H2: printed metal in the P/S gap is worse than no metal at 100 kHz.

## Transformer and hot spot

E 70/33/32, N87, 20 : 10, litz 436 and 889 x 0.1 mm, P-S-P; core 19.1 W, copper 15.9 W, 0.146 T, forced air 40 W/m²K at 40 °C ([AIPE-Workflows](https://github.com/AIPE-Labs/AIPE-Workflows) `df09ed6`, `examples/dab-10kw/results-linux`). The tool puts the hot spot in the secondary (103 °C); the core is at 77 °C. My quick network gives 55 K where the tool gives 62 K at the same place; not yet explained, and to be explained before pre-registration.

## Structures and baselines

| | Variant | Free parameters |
| --- | --- | --- |
| B0 | as published, dry | none |
| B1 | potted | conductivity 0.5 to 3 W/mK, fill region |
| B2 | B1 + plate on the core | plate thickness, coverage |
| B3 | B1 + slit rolled foil (0.05 to 0.2 mm) in the P/S gaps | thickness, position, overhang |
| S1 | printed metal bobbin and outer shell at the field nulls, slit so no turn closes | wall, slit, flange, overhang |
| S2 | printed ceramic barrier in the P/S gaps with branches to the core and end turns (alumina, AlN) | thickness, branch count and width |
| S3 | S1 + S2 | the union, at most 8 |

I advise against density-based optimisation: about 7 K to win does not justify it. Structures also keep B1's potting.

**Common constraints.** Same core, turns, current and outer envelope. Barrier and surface distance: 0.4 mm solid, 8 mm along surfaces, 800 V working voltage; these are our assumptions, not a claim of conformity to a standard. The slit must hold one turn's voltage (40 V). P/S capacitance no higher than B0; capacitance to the core is reported. Leakage change is reported.

**Planning material values, not yet sourced:** printed alumina 25 W/mK, printed AlN 150, printed aluminium alloy 150, copper 380 at 100 °C; smallest wall 0.4 mm metal, 0.5 mm ceramic.

## Method

- **Loss:** 2-D harmonic eddy-current finite elements, harmonics 1 to 7, two cross-sections (inside the window; end turns), at least three elements per skin depth. Litz as homogenised blocks with the published loss. Core loss from the topic 001 table. Loss and temperature iterated together.
- **Heat:** 3-D conduction on one eighth of the transformer, surface coefficient plus radiation. **Sink A:** air, 25 to 60 W/m²K, nominal 40. **Sink B:** one yoke face on a 40 °C cold plate through 2000 W/m²K.
- **3-D check:** harmonic GetDP on the best metal variant, for slit and end effects that 2-D cannot see.
- **Anchors first:** plate in a parallel field and in a transverse field, Dowell for a foil, composite wall, heated slab, the tool's 63 K. Tolerance 2 % for closed forms. Halving the mesh must change the added loss by less than 3 % and the hot spot by less than 0.3 K.
- **Tools:** scikit-fem 13.0.0, Gmsh 5.0.0, SciPy 1.18.1, GetDP 3.2.0; all install here.
- **Budget:** 200 evaluations and 10 seeds for each optimised variant, B1 to B3 included; median and range reported.
- **Band:** 500 paired draws over surface coefficient, pack conductivity (0.3 to 1.5 W/mK, an engineering judgement and probably the largest term), contact gaps, material values, core loss (topic 001) and copper loss. The tool's own two copper-loss methods differ: 9.3 W against 5.9 W for the primary.

## Outcomes

D = hot spot of the best baseline minus hot spot of the structure, both with their own loss, for each sink.

- **Confirmed:** median D at least 3 K and the 5th percentile above 0.
- **Refuted:** 95th percentile of D below 3 K.
- **Inconclusive:** anything else.

H2 is confirmed if the 0.4 mm copper sheet raises the hot spot over B1 in at least 95 % of draws. "Stops paying" is the frequency, 50 to 500 kHz at fixed voltage and current, where the metal variant's hot spot equals that of (a) the same variant without metal and (b) the best ceramic. A refutation in air with confirmation on the cold plate is a likely and useful outcome.

## Who checks

I build. One checker in a fresh context gets the claim, geometry and material table, not my code. It uses GetDP for the field and its own finite-volume code for heat, and checks added loss, hot spot and D for the best baseline and best structure.

## Inputs and rights

AIPE repositories (MIT): Workflows `df09ed6`, Magnetics-Design `6dcc848`, Magnetics-Database `59bd613`. Core loss: Princeton MagNet, as in topic 001. Printed-material values: open-access papers. **Blocked:** this session's network refuses `www.ncbi.nlm.nih.gov`, `www.mdpi.com`, `patents.google.com` and `api.crossref.org`, so I have opened no paper and cite none. Search summaries indicate that AlN in place of aluminium cooling bars, printed heat sinks between core and winding, and printed alumina transformer coolers all exist already. Novelty is therefore at most the optimised comparison with loss counted, and must be checked first.

## Compute, time box, risks

Timed on this machine: 2-D harmonic, 104,000 unknowns, 1.7 s; 3-D conduction, 69,000 unknowns, 4.4 s; 358,000 unknowns, 33 s, mostly assembly. The optimisation is about 6 variants x 2 sinks x 10 seeds x 200 = 24,000 evaluations: **about 10 h on 4 cores at 6 s each**. Coarse meshes for the search and fine ones for the finalists should cut that. 3-D GetDP is not timed.

Time box: 4 million tokens, report at 2. Close as inconclusive if the anchors fail after two repairs or the band on D stays wider than 7 K.

Risks: the pack conductivity swamps D; 2-D misses end-turn loss; contact gaps between printed part and litz decide the result; cracking of ceramic is not modelled.

## Hardware and figures

**Pieces:** the slit metal bobbin (S1) and the ceramic barrier (S2), as STL written by the code. **Loss:** short-circuit resistance at 100 kHz with and without the part; 1 W is about 5 mΩ on roughly 85 mΩ, resolvable with an impedance analyser. **Heat:** a known DC current in the windings, thermocouples in the secondary, paired difference to 0.5 K. Bands and criteria follow from the results.

**Figures:** (1) section with leakage field and hot spot; (2) hot spot against added loss for all variants, with bands, both sinks; (3) hot spot against frequency, metal against ceramic.

## Decisions needed

1. Accept sink B next to air? I recommend yes; without it at most about 7 K is in play.
2. Drop density-based optimisation? I recommend yes.
3. Ask the owner to allow the four hosts above, or have another session open the papers?

Not checked: every item marked as estimate, planning value or search summary.
