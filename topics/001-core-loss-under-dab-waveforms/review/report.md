# Checker report: 001 Core loss under dual-active-bridge flux waveforms

Independent recomputation of the builder's headline numbers, 2026-12-25.
The checker received the claims and the raw inputs only. Nothing in the
topic's `src/`, `results/`, `figures/`, `README.md` or `claims.md` was read,
imported or run, before or after the recomputation. `PREREGISTRATION.md`
(working-tree version, Deviations 1 to 11) and the repository's `AGENTS.md`
were read. No file outside `review/` was changed.

## Verdict per claim

Tolerances. Row statistics (C1 to C4, C7, C9) are deterministic functions of
the same table, so "agree" means equal at the precision the claim is printed
with. Interpolated values (C5, C6, C8b) are compared against the builder's own
stated uncertainty of the interpolation (about 1 % rms).

| Id | Claimed | Recomputed | Difference | Verdict |
| --- | --- | --- | --- | --- |
| C1 | shipped N87 sets reproduced by log-space OLS on sinusoidal rows with H_dc = 0, alpha and beta within 1e-6 | max abs(d alpha) 8e-15, max abs(d beta) 4e-15, k within 1.1e-13 relative; n = 338 / 357 / 364 / 367 | none | agree |
| C2 | design box, tri 50 %, zero bias: median e +37.5 (17) / +21.0 (18) / +9.5 (18) / -2.6 % (18); median abs e 5.4 % at 90 degC | +37.5 (17) / +21.0 (18) / +9.5 (18) / -2.6 % (18); 5.4 % | none | agree |
| C3 | held-out medians by waveform (24 numbers), development dwell 0.8 and tri 50 % (8 numbers) | all 32 numbers equal at 0.1 percentage point; n 59-60 (tri), 52-55 (dwell 0.8) | none | agree |
| C4 | DC bias 0 / 15 / 30 / 45 A/m, 16 medians | all 16 equal at 0.1 percentage point (n 24 to 32 per cell) | none | agree |
| C5 zero bias | 332.5 / 244.7 / 200.0 / 178.0 kW/m^3 | 330.0 / 242.2 / 197.9 / 175.7 (route A); 330.5 / 242.6 / 198.0 / 175.9 (route B) | -0.8 / -1.0 / -1.0 / -1.3 % (route A) | disagree, small and systematic; at the edge of the stated 1 % |
| C5 15 A/m | ratio 1.20 / 1.23 / 1.19 / 1.13 | 1.205 / 1.232 / 1.189 / 1.137 (A); 1.207 / 1.228 / 1.182 / 1.136 (B) | <= 0.008 | agree |
| C5 30 A/m | not covered at 0.1464 T, 100 kHz | largest amplitude near 100 kHz at 28..32 A/m is 0.137 T at every temperature | none | agree |
| C5 dwell 0.2 | 410.6 / 311.1 / 261.9 / 239.1 kW/m^3 | 410.1 / 309.8 / 260.5 / 237.9 (A); 408.5 / 309.2 / 260.0 / 237.0 (B) | -0.1 / -0.4 / -0.5 / -0.5 % (A) | agree within 1 % (same sign as above) |
| C6 model | iGSE 17.55 W (90 degC set), 46.6 W (25 degC set) | 17.55 W, 46.60 W; own iGSE with the 100 degC set 19.13 W | none | agree |
| C6 measured | 18.16 W at 90 degC (model -3.3 %); 33.9 W at 25 degC (+37.5 %); published 19.14 W is +5.4 % above measured 90 degC | 17.92 W (-2.1 %); 33.66 W (+38.4 %); +6.8 % | -1.3 % and -0.8 % in the measured loss; about 1 percentage point in each ratio | disagree in the second digit (follows from C5); sign and size class unchanged |
| C7 fit | c = 0.967, s = 0.627 | c = 0.967, s = 0.630 with M2 as defined; c = 0.967, s = 0.627 with M2 taken from the tool's evaluator on every row | 0.003 in s | agree, with a definition note (below) |
| C7 held-out biased, n = 14687 | 35.4 % / 16.7 % / 29.2 % (uncorrected / corrected / baseline) | n = 14687; 35.4 % / 16.8 % (16.7 % with the tool's evaluator) / 29.2 % | 0.1 percentage point | agree |
| C7 design box, n = 108 | 14.1 % / 14.4 % / 11.5 % | n = 108; 14.1 % / 14.4 % / 11.5 % | none | agree |
| C8a | tool at 90 degC: E 70/33/32, N87, 21:10, P-S-P, core 15.45 W, copper 16.24 W, total 31.68 W, rise 61.8 K; at 100 degC: 20:10, 19.13 W, 34.91 W, 63.0 K | identical to the printed digits (tool run by the checker, waveform source `sps`) | none | agree |
| C8b | measured table: still E 70/33/32 21:10; core 15.78 W, total 32.02 W (+1.1 %), rise 61.1 K; does not move the design | 21:10 has the lowest total of all ranked P-S-P candidates; core 15.57 W, total 31.81 W (+0.4 %) at 90 degC; rise not recomputed, bounded below 3 K | -1.3 % in core loss, -0.7 % in total | verdict agrees; numbers differ as in C5; rise not independently checked |
| C9 | 3C90 +5/+17/+14/+15 %, 3C94 +18/+14/+11/+14 %, N27 +24/+21/+17/+13 % (n = 9), N49 +18/+19/+20/+20 % (n = 7) | 3C90 +4.7/+16.9/+14.1/+15.4 (n = 54); 3C94 +17.8/+14.1/+10.7/+14.0 (n = 45); N27 +23.5/+20.6/+16.9/+12.7 (n = 9); N49 +17.9/+19.1/+20.1/+20.0 (n = 7) | none at the printed precision | agree |

Additional checks requested:

| Item | Result |
| --- | --- |
| (i) licence, source, checksums | Record `measurement.princeton-magnet-n87-core-loss`: licence `MIT`; source `PrincetonUniversity/magnet`, file `src/magnet/data/N87_database.h5`; source commit `8a6892e91ac622e42f8b9182a6dfe9094ceea97a`; upstream file SHA-256 `263c0087f6f43ccfd1b338d105abb6b9432be2cb85c59528539317f99b25bd63`; normalised rows SHA-256 `e8057e48f04cf6dfa3784609b29bdbf75a605d5960e6e62f85bb0000159d5753`, 142871 rows. The checker hashed the packaged rows file and obtained the same SHA-256. Quality flags in the record: `dc_bias_small_negative_values`, `third_party_unreviewed`. The upstream HDF5 file was not downloaded, so its checksum is quoted, not verified. |
| (ii) rows in the design box | 17 / 18 / 18 / 18 zero-bias 50 % triangular rows at 25 / 50 / 70 / 90 degC, about six per nominal frequency (89, 100, 112 kHz), B from 0.109 to 0.195 T. This is below the 20 rows the pre-registration requires for H1; Deviation 8 already reports H1 as inconclusive for that reason, and the checker concurs. |
| (iv) closed-form sanity | Own iGSE on a 50 % triangle with alpha = 2 gives 0.8105694691 of the sinusoidal value; the closed form (ratio of the mean squared dB/dt of a triangle and a sinusoid of equal amplitude) is 8/pi^2 = 0.8105694691. With alpha = 1 the ratio is 1 to 2e-16. A sinusoid sampled at 20000 points through the general piecewise-linear routine returns the Steinmetz value to 5e-9. |

## Method, and how the route differs

One script, `review/recompute.py` (with `review/recompute_design.py` for C8),
written from the definitions in the checker's brief.

- Data: tables exported by the checker with the database CLI; nothing taken
  from the builder.
- iGSE: own closed-form row formula; the angular integral through the gamma
  function, `2 sqrt(pi) Gamma((alpha+1)/2) / Gamma(alpha/2+1)`, checked against
  quadrature; parameters read from the tool's shipped sets at run time. As a
  second route the tool's own `LossEvaluator` was called on all 142871 N87 rows
  with the row's waveform as a piecewise-linear shape: where the tool uses the
  set of the row's temperature the two agree to 1e-15.
- C1: normal equations on centred log variables.
- C5: route A fits, per nominal frequency, a quadratic in ln B to ln P over the
  rows within a factor 1.6 of the target and interpolates linearly in ln f
  between the bracketing frequencies; route B is Delaunay-linear interpolation
  (`scipy.interpolate.griddata`) of ln P over (ln f, ln B). A narrower variant
  of route A (linear in ln B, factor 1.3) gives 330.3 / 242.4 / 197.9 /
  175.6 kW/m^3.
- C7: (c, s) by a simplex search on the sum of squares and, from a different
  start, by trust-region least squares (same result to four digits); baseline
  by trust-region least squares of the full iGSE row formula in log space per
  temperature.
- C8a: the design tool's API `design_transformer_from_waveforms` with the
  `inputs` block of the published record, waveform source `sps` (the builder
  used a Component Stress document), design temperature 373.15 K and 363.15 K.
- C8b: no patched tool. For every ranked P-S-P candidate of the 90 degC run:
  B from Faraday's law (E 70/33/32: 800 V / (4 x 100 kHz x N1 x Ae), Ae and Ve
  from the tool's core data), measured loss density from route A at that B and
  100 kHz, times Ve, plus the tool's copper loss of that candidate.

## Disagreements and ambiguities

### D1. Measured loss at the design point is about 1 % lower than claimed (C5, C6, C8b)

Both checker routes give 0.8 to 1.3 % less than the builder's value at every
temperature, and 0.1 to 0.5 % less for the trapezoid. To locate the source the
checker re-implemented the plane fit as the claim describes it (rows within a
factor 1.3 in f and 1.25 in B; written from that description after routes A
and B were final; `results/` was not opened). It returns 332.4 / 244.6 /
199.9 / 177.9 kW/m^3, the builder's numbers, with an rms residual of 0.6 to
1.1 %. Its residuals are not random, however: over the rows at 100 kHz the
plane lies +0.6 / +0.9 / +1.0 / +1.3 % above the measurements, because the
window spans five nominal frequencies (80 to 126 kHz) and the 100 kHz rows lie
below the plane through their neighbours. The builder's value is therefore
reproducible, but biased high against the rows measured at the design
frequency by about its own stated scatter. Which reading is "the" reference is
a choice: the pre-registered one is the plane fit; a reading that honours the
100 kHz rows gives the checker's values.

Both sets of numbers:

| Quantity | Builder | Checker (route A) |
| --- | --- | --- |
| Measured loss density, 25 / 50 / 70 / 90 degC, kW/m^3 | 332.5 / 244.7 / 200.0 / 178.0 | 330.0 / 242.2 / 197.9 / 175.7 |
| Measured core loss in E 70/33/32 at 90 degC, 20 turns | 18.16 W | 17.92 W |
| iGSE 90 degC set against it | -3.3 % | -2.1 % |
| Measured core loss at 25 degC | 33.9 W | 33.66 W |
| iGSE 25 degC set against it | +37.5 % | +38.4 % |
| Published 19.14 W against measured 90 degC | +5.4 % | +6.8 % |
| Core loss, 21 turns, measured table, 90 degC | 15.78 W | 15.57 W |
| Total loss of the selected design with measured table | 32.02 W (+1.1 %) | 31.81 W (+0.4 %) |

No conclusion changes: the pre-registered rule makes comparison B inconclusive
if the reference's uncertainty exceeds the difference between the two core
losses. The difference is 0.33 W (builder) or 0.12 W (checker); 1 % of the
reference is 0.16 W. With the checker's value the difference between the
tool's model and the table at 90 degC and 21 turns is inside the reference's
own uncertainty and should be worded as "no difference" (AGENTS.md section 3).

### D2. "M2" is not the set of the row's temperature on 528 development rows (C3, C7)

The brief defines M2 as iGSE with the shipped set for the row's temperature.
The tool's evaluator does something else on 528 of the 142871 N87 rows, all in
the development set and all at 49.95 to 50.01 kHz, just below the lower
frequency limit of the fitted sets:

- 59 rows at 50010 Hz and 25, 50 or 70 degC are evaluated with the 90 degC set
  (`set.magnet-fit-n87-90c`, whose range starts at 50010 Hz);
- 469 rows at 49950 to 50000 Hz are evaluated with a publication set for 25
  degC, alone or blended with the 100 degC datasheet-fit set.

On these rows the two readings differ by -70 % to +282 %. The effect on the
claims is small: s = 0.627 (tool's evaluator, the builder's number) against
0.630 (definition as given), corrected median abs e 16.7 % against 16.8 %;
the development medians of C3 quoted in the claim are unchanged at 0.1
percentage point (the development dwell 0.2 medians, not in the claim, move by
up to 2.3 percentage points). No held-out row is affected. The description of M2
should say that the tool selects the set, and that for these rows it is not
the set of the measured temperature.

### D3. What "core loss with the measured table" means in C8b

The claim says the replaced loss density "depends on B and core temperature".
The headline 15.78 W equals the described plane fit at 0.1394 T and 90 degC
(checker's diagnostic: 15.78 W), that is the design temperature, not the core
temperature. That is consistent with how the tool reports `core_loss` (at the
design temperature) and ranks candidates, so the comparison 31.68 W against
32.02 W is like for like. At the temperature the tool's own thermal solution
gives the core (72.6 degC) the picture differs: the tool's model gives 19.04 W
there (`losses_at_estimated_temperatures`), the table gives 17.41 W (checker,
linear in T between 70 and 90 degC), a difference of -1.63 W or -4.6 % of the
tool's 35.23 W total at its estimated temperatures, without re-solving the
thermal equilibrium. This is still inside the 5 % limit and the selection does
not change (21 turns: 33.64 W, 20 turns: 35.48 W, 19 turns: 37.70 W at the
core-node temperatures), but the margin to the threshold is much smaller than
"+1.1 %" suggests, and it has the opposite sign. The topic page should state
which total the threshold was applied to.

### Ambiguities that do not change a number materially

- Duty tolerance 0.05: all duties in the N87 table lie exactly on a 0.1 grid,
  so any tolerance below 0.1 selects the same rows.
- Zero bias: 167 rows have 0 < abs(H_dc) <= 2 A/m. With H_dc exactly 0 the
  design-box cell at 50 degC has 17 rows instead of 18 and its median e is
  +21.4 % instead of +21.0 %; the other cells are unchanged.
- Median against mean in the design box: +38.0 / +20.3 / +9.6 / -2.3 % (mean)
  against +37.5 / +21.0 / +9.5 / -2.6 % (median).
- The design box reaches beyond the fitted flux range of the shipped sets
  (0.151 T at 25 degC, 0.166 to 0.170 T at 50 to 90 degC): 9 of 17 rows at
  25 degC and 6 of 18 at the other temperatures are extrapolations in B.
  Restricted to rows inside the fitted range the medians are +32.9 / +20.5 /
  +12.2 / +0.9 %. The 25 degC figure in particular depends on this.
- C7 "corrected": the per-temperature zero-bias offset that is removed before
  fitting is not part of the corrected model in the claim's numbers. If it is
  applied as well, the held-out biased median abs e is 17.7 % instead of
  16.8 %, and 15.4 % instead of 14.4 % in the design box.
- Fitting (c, s) on biased development rows only gives the same values;
  without removing the zero-bias offsets it gives c = 0.820, s = 0.701.
- C9: the checker also obtained 3F4 +16.8/+14.0/+8.6/+8.3 % (n = 10-11),
  77 +28.2/+19.6/+17.6/+10.6 % (n = 9), 78 +22.8/+18.1/+18.0/+11.4 % (n = 9),
  3E6 (n = 2) and N30 (n = 4), all below the 20-row rule like N27 and N49.

## What was not checked

- The hot-spot rise of 61.1 K with the measured table (C8b). The thermal
  network was not re-implemented and the tool was not patched. Only a bound:
  the selected design shows 61.8 K at 35.23 W, a mean of 1.75 K/W, so a change
  of 1.63 W in core loss cannot move the rise by more than about 2.9 K, and the
  claimed -0.7 K has the expected sign.
- Whether the tool with a replaced evaluator would rank candidates of other
  cores differently in its own search (only the eight ranked P-S-P candidates of
  the unmodified 90 degC run were re-evaluated; PM 87/70 16:8 comes second
  with 33.00 W, the E 65/32/27 candidates are above 37 W). Candidates the
  unmodified tool rejected were not re-examined.
- The copper loss, leakage and thermal models of the tool, taken unchanged.
- Comparison A (100 degC against the table clamped at 90 degC) beyond the
  tool run itself.
- The bootstrap spreads, models M1, M3 (beyond C1) and M4, the correction for
  the nine other materials, the figures, `claims.md`, `HARDWARE-STAGE.md` and
  the wording of the topic page.
- The upstream HDF5 checksum (file not downloaded) and the equivalence of the
  `sps` waveform source with the builder's Component Stress document (the
  tool's documentation states it; the checker's run reproduces the claimed
  numbers, which supports it indirectly).
- No reference is listed: none was opened.

## Reproduce

From the topic directory, with the pinned environment:

```
<venv>/bin/python review/recompute.py --scratch <scratch dir> --record <AIPE-Workflows>/examples/dab-10kw/results-linux/tasks/magnetics-transformer-design/magnetics-design-result.json
```

It exports the tables, prints the log stored as `review/run.log` and writes
`review/recomputed.json`; run time about 10 s. `--skip-design` leaves out C8.

Bug fixed in the checker's own code during the work: the first version of the
C8b estimate used the volume of E 70/33/32 for the PM 87/70 and E 65/32/27
candidates in its printed lines; corrected to each candidate's own volume
before any number was compared with a claim; a crash on candidates
without a core-node temperature (lumped thermal estimate) was fixed likewise. No method was changed after
comparison with the claimed values; the plane-fit and tool-evaluator variants
were added afterwards as labelled diagnostics.

Tool versions: Python 3.13.18; aipe-magnetics-database 0.5.0;
aipe-magnetics-design 0.8.0; aipe-electrical 0.6.0; aipe-core 0.2.3;
numpy 2.5.5; scipy 1.18.1; pandas 3.1.2. Reference design record:
AIPE-Workflows tag `v0.5.1`, commit `e0d11fb5dc48f56d6843c7e042d74b1f6ca423d8`.

Human review: none of this report has been reviewed by a person.
