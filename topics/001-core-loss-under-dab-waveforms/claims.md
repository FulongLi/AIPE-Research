# Claims: 001 Core loss under dual-active-bridge flux waveforms

"Measurements" below are the open Princeton MagNet tables (one toroid per
material) as distributed by the AIPE Magnetics Database 0.5.0. No claim
concerns hardware of AIPE.

| Id | Claim | Evidence type | Tolerance | Result file | Commit | Checked by the checker |
| --- | --- | --- | --- | --- | --- | --- |
| C1 | The shipped N87 sets `set.magnet-fit-n87-{25,50,70,90}c` are reproduced from the table's sinusoidal zero-bias rows by a log-space least-squares fit; iGSE of the tool equals an own implementation and the closed forms. | analysis | exponents 0.01, loss 1 %, closed forms 0.1 % to 0.5 % (all met; see file) | `results/anchors.json` | cd39e2e | agrees (own fit; exponents to rounding) |
| C2 | The published reference design (E 70/33/32, N87, 20 : 10, 0.146 T, 19.1 W core, 35.0 W total) is reproduced from the analytical single-phase-shift model through the design tool. | analysis | 1 % (met: core 0.02 %, total 0.40 %) | `results/anchors.json` | cd39e2e | agrees for the tool run of the two design temperatures (its own waveform source); the published record itself not re-derived |
| C3 | In the design box (85 to 120 kHz, 0.10 to 0.20 T, 50 % triangle, zero bias) the shipped iGSE differs from the measured N87 rows by a median of +38 % / +21 % / +10 % / -3 % at 25 / 50 / 70 / 90 degC. H1 (within 20 % everywhere) is inconclusive by the row-count rule (17 to 18 rows, 20 required). | comparison with open measurements (Princeton MagNet) | 5th to 95th percentile of the rows at 25 degC: +29 % to +47 %; at 90 degC: -14 % to +8 % | `results/heldout_verdicts.json` | feeef5d | agrees, rows and medians identical; notes that the 25 degC value depends on rows above the fitted flux range of the set |
| C4 | The shipped iGSE underestimates increasingly with dwell: held-out band, zero bias, median error +23 % / +18 % / +12 % / +8 % for the triangle and -30 % / -29 % / -20 % / -8 % at dwell fraction 0.8 (development rows: -41 % / -42 % / -30 % / -21 %). Systematic by the pre-registered definition at dwell 0.8 for 25 to 70 degC. | comparison with open measurements (Princeton MagNet) | percentile ranges per cell in the file | `results/map_heldout_by_waveform_T.csv`, `results/map_dev_by_waveform_T.csv` | feeef5d | agrees, all medians equal at 0.1 percentage point |
| C5 | DC bias is not modelled and is large: held-out band, 50 % triangle, 0.03 to 0.1 T, median error of the shipped iGSE -13 % / -17 % / -13 % / -7 % at 15 A/m, -47 % / -51 % / -48 % / -42 % at 30 A/m, -65 % / -67 % / -65 % / -59 % at 45 A/m. At the design point the measured loss at 15 A/m is 1.20 / 1.23 / 1.19 / 1.13 times the zero-bias value; 30 A/m is not covered there. | comparison with open measurements (Princeton MagNet) | reference scatter 1.3 % rms; window halving 0.6 % | `results/map_heldout_by_bias.csv`, `results/design_bias_sensitivity.csv` | feeef5d | agrees for the medians and the 15 A/m ratio; its two other interpolations of the table at the design point lie about 1 % below the builder's (D1) |
| C6 | The bias factor `F = 1 + c (1 - s ((T - 25)/65)^2) (H_dc/30)^2`, c = 0.967, s = 0.627 (N87, fitted on development rows) survives the held-out test: median absolute error on biased held-out rows 16.7 % against 29.2 % for the refitted baseline and 35.4 % uncorrected. It does not improve the design box (14.4 % against 11.5 % baseline). Same form on other materials: survives for 3C90, 3C94, N27, N30; does not survive for 3F4, 77, 78, N49; not testable for 3E6. | comparison with open measurements (Princeton MagNet) | bootstrap over frequency x temperature blocks, 10 seeds: ratio corrected / baseline 0.57 (range 0.57 to 0.58) | `results/correction_heldout.csv`, `results/correction_fit_dev.json`, `results/heldout_verdicts.json` | feeef5d | agrees on fit and held-out errors; notes that on 528 development rows near 50 kHz the tool selects another set than the row's temperature (D2) |
| C7 | The error does not move the reference design: at 90 degC the design tool selects the same core and turns with measured loss as with iGSE; total loss +1.1 % at the design temperature and -3.7 % at the estimated operating temperatures, hot-spot rise -0.8 K. H2 confirmed in the covered comparison. At 100 degC (not covered by the table) the turns change from 20 to 21; not decided. | analysis (design calculation) with loss from open measurements (Princeton MagNet) | thresholds 5 % and 3 K; reference scatter 1.3 % rms; window halving 0.6 % | `results/design_consequence.json` | cd39e2e | verdict agrees (21 turns lowest, inside the thresholds); core loss about 1 % lower with its interpolation (D1); asked which total the threshold applies to (D3, now both are given); hot-spot rise not recomputed |
| C8 | The published design held fixed: the table gives 18.2 W core loss at 90 degC, 20.4 W at 70 degC and 33.9 W at 25 degC, against 17.6 W, 22.2 W and 46.6 W from the shipped iGSE at those temperatures and the published 19.1 W (100 degC set). | analysis with loss from open measurements (Princeton MagNet) | reference scatter 1.3 % rms; window halving 0.6 %; transfer to the E core not quantified | `results/design_fixed_published.csv` | feeef5d | tool values agree; measured values about 1 % lower with its interpolation (D1) |

Evidence types: analysis; circuit simulation; field simulation; comparison with
open measurements (name the source). No circuit or field simulation was run in
this topic.

Validity envelope: N87 toroid R34 x 20.5 x 12.5 of the Princeton MagNet data
set; 85 to 120 kHz for held-out statements, 50 to 450 kHz for development
statements; 0.01 to 0.28 T; 25 to 90 degC; DC bias 0 to 45 A/m (0 and 15 A/m
at the design flux amplitude); sinusoidal, triangular and flat-topped
trapezoidal flux. Not included: three-slope flux, temperatures above 90 degC,
core shape, gaps, copper loss, thermal model.

## What would change the conclusion

- Measurements on the wound E 70/33/32 outside the bands of
  `HARDWARE-STAGE.md` (the toroid table would then not transfer).
- A DC bias of 15 A/m or more in the converter: core loss then rises by
  13 % to 23 %, which
  alone exceeds the 10 % threshold on core loss, though not on total loss.
- Integrating the leakage into the transformer (dwell) or a voltage ratio
  away from 1 (three-slope flux, not covered).
- Loss data between 90 and 100 degC that depart from the 90 degC values; the
  comparison at the published design temperature is open.
- More zero-bias triangular rows in the design box would turn H1 from
  inconclusive into a verdict.

## What a human has and has not reviewed

Nothing has been reviewed by a human. Builder and checker are AI agents working
in separate contexts; the checker recomputed the headline numbers from the raw
tables with its own code (`review/`). The owner has not reviewed code, numbers
or text. The source measurements are marked by the database as third-party and
unreviewed by AIPE.
