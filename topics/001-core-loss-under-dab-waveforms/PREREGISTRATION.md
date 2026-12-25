# Pre-registration: 001 Core loss under dual-active-bridge flux waveforms

Committed before the first result. Changes go under "Deviations" with a date.

What was looked at before this file was written, so that the reader can judge
it: the documentation and source of the four AIPE tools, the published record
of the reference design (AIPE-Workflows `examples/dab-10kw`), the metadata of
the measurement records, and the independent variables of the N87 table
(frequency, flux amplitude, duty, temperature, DC bias: counts and ranges, with
the loss column dropped before anything was printed). Five sinusoidal rows with
their loss were printed by the database CLI as a format sample. No model was
evaluated against any measured loss.

## Question

How far are the Steinmetz equation and iGSE, as the AIPE magnetics design tool
uses them, from measured core-loss density under the triangular and trapezoidal
flux waveforms of a dual active bridge (DAB), as a function of dwell time,
temperature and DC bias; and does that error move the design of the transformer
of the 10 kW, 800 V to 400 V, 100 kHz, 35 uH reference converter (core, turns,
loss, temperature rise)?

## Hypothesis

H1 (error map). At zero DC bias and 50 % triangular flux, iGSE with
sinusoidal-fit parameters is within 20 % of the measured loss density
(median absolute relative error) at the reference design's frequency and flux
amplitude. It underestimates increasingly with dwell fraction and with DC bias.
That Steinmetz-type models err under non-sinusoidal excitation and bias is
published general knowledge and is not a claim of this topic; the size for this
tool, material and design is.

H2 (design). The error does not move the reference design: same core and turns,
total transformer loss within 10 %.

## Models compared

All models predict loss density `Pv` in W/m^3 from frequency `f`, flux
amplitude `B` (half the peak-to-peak value, as tabulated), the waveform class
and duties, and temperature `T`. None of them takes DC bias as an input.

| Id | Model | Parameters | Tuning |
| --- | --- | --- | --- |
| M1 | Steinmetz equation `k f^a B^b`, waveform ignored | shipped with AIPE Magnetics Design 0.8.0 for the material and temperature (sets `set.magnet-fit-<material>-<T>c`; for N87 at 100 degC `set.tdk-datasheet-fit-n87-100c`), read through the tool's API at run time | none here |
| M2 | iGSE on the piecewise-linear flux waveform, computed by the tool | the same shipped sets | none here |
| M3 | iGSE, own implementation | `k, a, b` fitted here by least squares in log space to the sinusoidal, zero-bias rows of the table, per temperature, over the whole table range | 3 parameters per temperature, sinusoidal rows only |
| M4 | iGSE, own implementation | as M3 but fitted only to sinusoidal zero-bias rows with 50 kHz <= f <= 200 kHz and B >= 0.03 T (a local fit around the design frequency) | 3 parameters per temperature, sinusoidal rows only |
| R | reference: the measured table itself | none | none |

M2 is the model whose error is the headline, because it is what the published
design used. M3 exists to show whether the shipped sets are reproducible from
the table (they are declared as fits to the same sinusoidal rows); M4 to show
how much of the error is a matter of fit window.

The reference R at an arbitrary operating point (needed for the design step) is
a local regression in log space, `ln Pv = c0 + c1 ln f + c2 ln B`, over the
rows of the same waveform class and duty (within 0.05), the same temperature
set point and |H_dc| <= 2 A/m, with f within a factor 1.3 and B within a factor
1.25 of the target. It is used only where the selected rows bracket the target
in both f and B and number at least 8; otherwise the point is reported as not
covered. Its uncertainty is the RMS residual of that local fit (scatter of the
source data about a smooth surface). Between temperature set points the
reference is interpolated linearly in T; above the highest measured temperature
it is not extrapolated: the value at the highest measured temperature is used
and flagged. For a dwell fraction between two tabulated duty sets the reference
is interpolated linearly in dwell fraction between the two bracketing sets.

## Metric

Per measured row `i` and model `m`:

- signed relative error `e = Pv_model / Pv_measured - 1`;
- absolute relative error `|e|`.

Summarised per region as the median of `e`, the 5th to 95th percentile range of
`e`, the median of `|e|`, and the row count. Regions are the cells of:
frequency band (the table's nominal frequencies grouped in octave thirds),
flux amplitude (0.01-0.03, 0.03-0.1, 0.1-0.2, 0.2-0.3 T), waveform class and
dwell fraction (sinusoidal; triangular 50 %; triangular asymmetric;
trapezoidal with dwell fraction 0.2, 0.4, 0.6, 0.8; other trapezoidal),
temperature set point (25, 50, 70, 90 degC), DC bias (|H_dc| <= 2 A/m; then
bands of 10 A/m). A cell with fewer than 20 rows is reported as not covered.
An error is called systematic in a region if the median signed error is outside
+-10 %, the 5th to 95th percentile range excludes zero or at least 80 % of rows
share the sign, and the cell holds at least 50 rows.

## Which rows correspond to the DAB

The magnetising flux of the DAB transformer is the integral of the voltage
across the magnetising branch. With single-phase-shift modulation and total
series inductance split as a fraction `s` on the primary side and `1 - s` on
the secondary side (referred), that voltage is `(1 - s) v_p + s v_s'`.

- Reference design (`s` close to 1: 35 uH external on the primary, leakage
  about 1.6 uH): the voltage is the square wave of the secondary bridge, the
  flux is a 50 % triangle whose amplitude is set by the output voltage and does
  not depend on load or phase shift. Corresponding rows: waveform triangular
  with |duty_p - 0.5| <= 0.05.
- Integrated-leakage variant (`s = 0.5`, voltage ratio `d = n V2 / V1 = 1`):
  flat-topped trapezoid with total dwell fraction `phi / pi`. Corresponding
  rows: trapezoidal with |duty_p - duty_n| <= 0.05, dwell fraction
  `1 - duty_p - duty_n`. The table holds dwell fractions 0.2, 0.4, 0.6, 0.8;
  the nominal phase shift of 22.5 deg gives 0.125, which lies between the
  50 % triangle (0) and 0.2.
- For other `s` or `d` not equal to 1 the flux has three slopes with a sloping
  "dwell". The table holds no such waveform; these cases are reported as not
  covered, not approximated.

"Design box" for the reference transformer: 85 kHz <= f <= 120 kHz and
0.10 T <= B <= 0.20 T (the published design is at 100 kHz and 0.146 T; the
output-voltage range 350 to 450 V moves B between 0.128 and 0.165 T).

DC bias: the DAB has no intended DC flux. A DC magnetising current `I_dc` from
volt-second imbalance gives `H_dc = N1 I_dc / l_e`. The error is mapped against
the table's `H_dc`, and the bias at which the loss at the design point rises by
10 % is reported, converted to `I_dc` for the reference transformer. No claim is
made about how much bias a real converter has.

## Baseline

For the error map the baseline is the tool as shipped (M2); M1, M3, M4 are
comparisons with no tuning beyond what the table above states.

For the correction (only if the map shows a systematic error): one correction
with at most two free parameters per material, multiplying iGSE, in dwell
fraction or in DC bias. Its baseline is iGSE with `k, a, b` refitted on exactly
the rows the correction is fitted on (the same development rows, non-sinusoidal
included), so the baseline has at least the same tuning budget (three free
parameters per temperature against two per material on top of M3).
Deterministic least squares in log space; no optimiser seeds are involved. The
spread of each summary statistic is reported from a bootstrap over
(frequency band x temperature) blocks, 10 seeds of 200 resamples each, as median
and range.

## Data

| Data set | Source | Version or commit | Licence | Use | Held out |
| --- | --- | --- | --- | --- | --- |
| `measurement.princeton-magnet-n87-core-loss` (142 871 rows) | Princeton MagNet packaged scalar database, through AIPE Magnetics Database 0.5.0 (PyPI `aipe-magnetics-database`) | upstream commit `8a6892e91ac622e42f8b9182a6dfe9094ceea97a`; upstream file SHA-256 `263c0087f6f43ccfd1b338d105abb6b9432be2cb85c59528539317f99b25bd63` | MIT (as recorded by the database) | error map, reference for the design, correction | rows with 85 kHz <= f <= 120 kHz (the design band), all waveforms, temperatures and bias |
| the nine other `measurement.princeton-magnet-*-core-loss` tables (3C90, 3C94, 3E6, 3F4, 77, 78, N27, N30, N49) | same | same commit; checksums recorded in `data/README.md` at run time | MIT | error map per material (M1, M2 only) | same band |
| shipped Steinmetz sets | AIPE Magnetics Design 0.8.0 / AIPE Magnetics Database 0.5.0 | tags `v0.8.0`, `v0.5.0` | as declared by the tools | M1, M2 | - |
| reference design record | AIPE-Workflows `examples/dab-10kw/results-linux/tasks/magnetics-transformer-design` | tag `v0.5.1` | as declared by the repository | values to reproduce | - |

The tables are fetched at run time from the pinned package and verified by
checksum; they are not copied into this repository. No manufacturer datasheet
value is copied into this repository; the N87 100 degC set is read from the
tool at run time and only results computed with it are stored.

Split and order of work. The split is by region: the whole design band
(85 to 120 kHz) is held out, so that no neighbour in flux amplitude of a
held-out point is in the development set.

1. Sanity anchors, then the error map on the development rows (all rows outside
   the band).
2. Decision whether an error is systematic; if so the correction's form is
   fixed and fitted on development rows.
3. The held-out band is opened once: error map of M1 to M4, and the correction
   against its baseline, are evaluated on it in one run. Nothing is refitted
   afterwards.
4. The design step uses the reference R inside the band (it needs it); it runs
   after step 3.

The published map shows development and held-out rows together and labels them.

## Design consequence

The reference design is rerun with AIPE Magnetics Design 0.8.0
(`design_transformer_from_waveforms`, excitation from the analytical
single-phase-shift model of AIPE Electrical Design 0.6.0 at the nominal point,
all other inputs as in the published record). Then the same run is repeated with
the tool's core-loss evaluator replaced by the reference R (N87 only), for the
flux waveform the converter produces. Because the table ends at 90 degC and the
published design temperature is 100 degC, two comparisons are made:

- A, as published: design temperature 100 degC; iGSE with the shipped 100 degC
  set against R clamped at 90 degC (flagged: the temperature is not covered).
- B, covered: both designs at a design temperature of 90 degC; iGSE with the
  shipped 90 degC set against R.

Compared: selected core, turns, peak flux density, core loss, total loss,
hot-spot temperature rise, and the ranking of the feasible candidates.
Comparison B decides; A is reported beside it.

The table was measured on one small toroid per material (R34 x 20.5 x 12.5 for
N87). The reference transformer is a large E core. Whatever this step finds is a
statement about the design calculation with a different loss input, not about a
built transformer.

## Thresholds

Error map (H1):

- Confirmed if the median `|e|` of M2 on held-out rows in the design box,
  triangular 50 %, |H_dc| <= 2 A/m, is at most 20 % at every temperature set
  point.
- Refuted if it exceeds 20 % at any temperature set point.
- Inconclusive if that cell holds fewer than 20 rows at any temperature.

"The error moves the design" (comparison B):

- Moves the design if any of: the selected core changes; the primary or
  secondary turns of the selected design change; the total transformer loss of
  the selected design changes by more than 10 %; its hot-spot temperature rise
  changes by more than 5 K; the selected design becomes infeasible under the
  published limits.
- Does not move the design if core and turns are unchanged, total loss changes
  by at most 5 % and hot-spot rise by at most 3 K.
- Inconclusive if in between, if the reference does not bracket the design
  point, or if the reference's own uncertainty at the design point (RMS
  residual of the local fit) is larger than the difference between the two core
  losses.

Correction:

- Survives if on held-out rows of the region it addresses it lowers the median
  `|e|` by at least one third relative to its baseline and does not raise the
  median `|e|` on held-out rows outside that region by more than 2 percentage
  points.
- Otherwise it is reported as not surviving.

## Sanity anchor

Before any comparison with measured loss:

1. The tool's closed form: iGSE on a sinusoid equals the Steinmetz equation with
   the same parameters; own implementation and tool agree within 0.1 %; iGSE on
   a 50 % triangle against the closed-form ratio to the sinusoidal value within
   0.5 %.
2. The shipped N87 sets `set.magnet-fit-n87-{25,50,70,90}c` are reproduced from
   the sinusoidal zero-bias rows of the table with the method the tool
   documents: exponents within 0.01, predicted loss at 100 kHz and 0.1 T within
   1 %.
3. The published reference design is reproduced: E 70/33/32, N87, 20 : 10,
   0.1464 T, core loss 19.14 W, total loss 35.05 W, each within 1 %.

If an anchor fails, the failure is reported and the work that depends on it
stops until it is explained.

## Validity envelope

N87 and nine further MnZn and NiZn ferrites as one toroid specimen each;
50 to 450 kHz; 0.01 to 0.28 T amplitude; 25 to 90 degC; |H_dc| up to about
60 A/m; sinusoidal, triangular and flat-topped trapezoidal flux. The models
include no DC bias, no relaxation, no minor loops, no core-shape or
flux-crowding effect, no dimensional resonance. Copper loss, leakage and
temperature rise are taken from the design tool unchanged and are themselves
unvalidated analytical estimates.

## Time box

At most 5 million tokens of agent work including the checker. If the error map
cannot be computed in the design box, or the anchors cannot be reproduced, the
topic is closed as inconclusive and says why.

## Deviations

2026-12-25, after the sanity anchors and the map on development rows, before the
held-out band was opened (this entry is committed together with the development
results and the fitted correction, and before any held-out result exists):

1. Frequency bands. "Octave thirds" is implemented as the band edges 45, 56.5,
   75, 85, 120, 150, 190, 240, 300, 375, 460 kHz, chosen so that the held-out
   band is exactly one band. Each band holds one to three of the table's nominal
   frequencies.
2. DC-bias bands. The table's bias levels are 0, 15, 30, 45 and 60 A/m, not a
   continuum; the bands are those levels (edges 2, 22.5, 37.5, 52.5, 67.5 A/m),
   not bands of 10 A/m.
3. M3 and M4 are fitted to sinusoidal rows with `H_dc` exactly 0, which is the
   selection the design tool documents for its shipped sets, not |H_dc| <= 2 A/m.
   Anchor 2 showed that M3 then reproduces the shipped N87 sets to rounding, so
   M3 is the same model as M2 wherever the tool selects a `magnet-fit` set.
4. The development map showed two systematic errors of M2 for N87 under the
   pre-registered definition: underestimation growing with dwell fraction
   (median -41 % to -21 % at dwell 0.8) and underestimation growing with DC
   bias (measured loss about 1.2 times the zero-bias value at 15 A/m and about
   1.8 times at 30 A/m at 25 degC). One correction is allowed. The DC-bias
   correction is chosen, because the reference design's flux is a triangle
   without dwell, so a dwell correction could not bear on it. Its form, fixed on
   development rows only:
   `F = 1 + c (1 - s ((T - 25 degC) / 65 K)^2) (H_dc / 30 A/m)^2`,
   multiplying the shipped iGSE (M2), with `c` and `s` free per material. The
   exponents 2 were chosen by inspection of development rows and are not free
   parameters of the fit; a reader may count them as tuning. Fit: least squares
   on `ln(measured / M2) - ln F` after removing the zero-bias median of
   `ln(measured / M2)` per temperature, on all development rows of the material.
   Baseline as pre-registered: iGSE with `k, alpha, beta` refitted per
   temperature on the same development rows.
5. The region the correction addresses is: held-out rows with |H_dc| > 2 A/m,
   all waveform classes. "Outside" is held-out rows with |H_dc| <= 2 A/m.
6. The same correction form is fitted and tested for the nine other materials
   as well (same rule, same thresholds), as a test of whether the form
   transfers. The verdict for N87 is the topic's; the others are reported beside
   it.

2026-12-25, after the held-out band was opened:

7. The first run of the held-out stage wrote the per-row evaluation and the
   table `results/correction_heldout.csv` and then stopped with an error while
   assembling the verdicts (material 3E6 has no held-out rows with DC bias).
   The stage was rerun with that case handled. No model, parameter, region or
   threshold was changed between the two runs.
8. H1 cannot be decided under its own rule: the design-box cell holds 17 or 18
   rows per temperature, fewer than the 20 the pre-registration requires. The
   verdict is reported as inconclusive and the values are reported beside it.
9. Comparison B (design temperature 90 degC) is covered by the table for the
   selected design and the other ranked E-core candidates, whose core
   temperatures in the tool's thermal network are 71 to 84 degC (the ranked
   PM 87/70 candidates use the tool's lumped surface estimate, which reports no
   core temperature). During its thermal iteration the design tool also asks
   for loss at core temperatures above 90 degC for candidates that end up too
   hot; for those evaluations the 90 degC value of the table is used, as
   pre-registered for temperatures above the measured range. The core
   temperature of every ranked candidate is recorded in
   `results/design_consequence.json`.
10. The bands of the hardware predictions (`HARDWARE-STAGE.md`) are assumptions
    about the transfer from the toroid specimen to the wound E core. They were
    set after the results were known and are not derived from data.
11. The published values used by the third sanity anchor are read at run time
    from the tagged record of AIPE-Workflows (commit
    `e0d11fb5dc48f56d6843c7e042d74b1f6ca423d8`), not from this file.

2026-12-25, after the checker's report (`review/report.md`):

12. "Total transformer loss of the selected design" was not defined precisely
    enough. The design tool reports the total at the design temperature and,
    separately, the losses at the temperatures its thermal model estimates.
    Both changes are now computed and the larger in magnitude is held against
    the thresholds. The verdict of comparison B is unchanged by this.
13. M2 is the model as the tool evaluates it: the tool selects the parameter
    set. On development rows of N87 just below and at the lower frequency
    limit of the fitted sets it selects a set other than that of the row's
    temperature. The description of M2 in the table above ("for the material
    and temperature") is to be read that way.
14. The checker's two other interpolations of the table at the design point
    lie about 1 % below the pre-registered local regression. The
    pre-registered reference is kept and the difference is published.
15. H1 is additionally reported for the rows inside the fitted flux range of
    each shipped set. This is a description added after the result; it does
    not replace the pre-registered cell.

