# 001 Core loss under dual-active-bridge flux waveforms

State: software stage complete (hardware open). Nothing here was built or
measured by AIPE; the measurements are the open Princeton MagNet tables, taken
on one small toroid per material.

## Question

How far are the Steinmetz equation and iGSE, as the AIPE magnetics design tool
uses them, from measured core loss under the triangular and trapezoidal flux
of a dual active bridge, with dwell time, temperature and DC bias; and does
that error move the transformer design of the 10 kW reference converter?

## Finding

1. **The error does not move the reference design.** With the core-loss density
   taken from the measured N87 table instead of iGSE, at the highest
   temperature the table covers (90 degC), the design tool selects the same
   core and turns (E 70/33/32, 21 : 10);
   total transformer loss changes by +1.1 %
   and the hot-spot rise by -0.8 K
   (pre-registered thresholds for "does not move": at most 5 % and 3 K).
2. **At the design point the shipped iGSE is close when the core is hot and far
   off when it is cold.** For the 50 % triangle at 100 kHz and 0.10 to 0.20 T,
   zero bias, the median error of iGSE with the tool's shipped parameters
   against the measured rows is +38 % at 25 degC,
   +21 % at 50 degC, +10 % at 70 degC and
   -3 % at 90 degC (17 to 18 rows per
   temperature, held out). The pre-registered hypothesis (within 20 % at every
   temperature) is formally **inconclusive**, because the cell holds fewer than
   the 20 rows required; taken at face value the numbers refute it at 25 and
   50 degC and meet it at 70 and 90 degC.
3. **Dwell.** iGSE falls behind the measured loss as the flux dwells: in the
   held-out band the median error goes from +23 % / +18 % / +12 % / +8 %
   (triangle; 25 / 50 / 70 / 90 degC) to -30 % / -29 % / -20 % / -8 %
   at a dwell fraction of 0.8. This matters only for a transformer with
   integrated leakage; the reference design keeps the series inductance outside
   the transformer and its flux is a triangle at every load.
4. **DC bias is the large unmodelled term.** At 15 A/m the measured loss at the
   design point is 1.20 / 1.23 / 1.19 / 1.13
   times the zero-bias value (25 / 50 / 70 / 90 degC). For 20 turns on an
   ungapped E 70/33/32 that field is 0.11 A of
   DC magnetising current; with the residual gap the design tool assumes it is
   about 0.14 A. At 30 A/m the
   table does not reach the design flux amplitude; at lower amplitude
   (0.03 to 0.1 T) iGSE then gives about half the measured loss
   (median error -47 % / -51 % / -48 % / -42 %).
5. **A two-parameter bias factor survives the held-out test for N87, but not
   where the design sits.** `F = 1 + c (1 - s ((T - 25)/65)^2) (H_dc/30 A/m)^2`
   with c = 0.967, s = 0.627, fitted on rows outside 85 to 120 kHz, lowers
   the median absolute error on held-out biased rows from
   35.4 % to
   16.7 %; iGSE refitted on
   the same rows reaches 29.2 %
   (reduction against that baseline 43 %, threshold one third).
   In the design box (50 % triangle, 0.10 to 0.20 T, biased) it does not help:
   14.1 % uncorrected,
   14.4 % corrected,
   11.5 % baseline.

![Error at the design point against temperature](figures/fig1_design_point_error.png)

*Figure 1. Comparison of the design tool's iGSE with open measurements
(Princeton MagNet, N87 toroid), read from the table at 100 kHz and 0.146 T.
Not a measurement of the reference transformer.*

![Error against dwell fraction](figures/fig2_error_vs_dwell.png)

*Figure 2. Comparison with open measurements, held-out band 85 to 120 kHz,
zero bias, median over rows of all flux amplitudes.*

![DC bias](figures/fig3_dc_bias.png)

*Figure 3. Comparison with open measurements, held-out band. Left: error of the
shipped iGSE against DC bias. Right: the bias factor against its baseline.*

## The design consequence in numbers

| Run | Loss model | Selected design |
| --- | --- | --- |
| B, 90 degC (covered by the table; decides) | iGSE, shipped 90 degC set | E 70/33/32, 21 : 10, 0.139 T, core 15.4 W, copper 16.2 W, total 31.7 W, hot-spot rise 62 K |
| B, 90 degC | measured table | E 70/33/32, 21 : 10, 0.139 T, core 15.8 W, copper 16.2 W, total 32.0 W, hot-spot rise 61 K |
| A, 100 degC (as published; not covered) | iGSE, shipped 100 degC set | E 70/33/32, 20 : 10, 0.146 T, core 19.1 W, copper 15.8 W, total 34.9 W, hot-spot rise 63 K |
| A, 100 degC | measured table held at its 90 degC value | E 70/33/32, 21 : 10, 0.139 T, core 15.8 W, copper 16.2 W, total 32.0 W, hot-spot rise 61 K |

- Run A is reported, not decided: the table ends at 90 degC. There the
  turns change from 20 to 21 and total loss
  by -8.4 %. The same change of turns appears between
  the tool's own two runs (100 degC set against 90 degC set), so it is a
  property of which shipped parameter set is in force, not of the comparison
  with measurements.
- The published design held fixed (E 70/33/32, 20 : 10, 0.146 T) and re-priced
  with the measured table: core loss 18.2 W against the published
  19.1 W, total 33.9 W against 34.9 W,
  hot-spot rise 62 K against 63 K.
- Error bar this puts on the published core loss of 19.1 W, from the
  table alone: 18.2 W at a core temperature of 90 degC,
  20.4 W at 70 degC, 33.9 W at 25 degC (cold start);
  over the output-voltage range at 90 degC 12.4 W (350 V) to
  25.4 W (450 V); times
  1.13 to 1.23
  if 15 A/m of DC bias is present. The tool's own value with the cold-core set
  is 46.6 W at 25 degC.
- With integrated leakage (flat dwell, nominal phase shift, dwell fraction
  0.125) the error of iGSE at the design point would be
  +25 % / +10 % / +1 % / -10 % (25 / 50 / 70 / 90 degC).

## Other materials (held-out band, 50 % triangle, zero bias, shipped iGSE)

| Material | Median error at 25 / 50 / 70 / 90 degC | Rows per temperature (minimum) | Bias factor on held-out rows |
| --- | --- | --- | --- |
| N87 | +23 % / +18 % / +12 % / +8 % | 59 | survives |
| 3C90 | +5 % / +17 % / +14 % / +15 % | 54 | survives |
| 3C94 | +18 % / +14 % / +11 % / +14 % | 45 | survives |
| 3E6 | +11 % / +2 % / +2 % / +3 % | 2 (below the 20-row rule) | not testable |
| 3F4 | +17 % / +14 % / +9 % / +8 % | 10 (below the 20-row rule) | does not survive |
| 77 | +28 % / +20 % / +18 % / +11 % | 9 (below the 20-row rule) | does not survive |
| 78 | +23 % / +18 % / +18 % / +11 % | 9 (below the 20-row rule) | does not survive |
| N27 | +24 % / +21 % / +17 % / +13 % | 9 (below the 20-row rule) | survives |
| N30 | +1 % / +1 % / -1 % / -3 % | 4 (below the 20-row rule) | survives |
| N49 | +18 % / +19 % / +20 % / +20 % | 7 (below the 20-row rule) | does not survive |

## Limits

- One toroid per material (N87: R34 x 20.5 x 12.5). Agreement of a model with
  the table is not agreement with a built E 70/33/32 transformer: core shape,
  flux crowding, lot and mating gap are outside the data. Every design
  statement above is a statement about the design calculation.
- The table ends at 90 degC; the published design temperature is 100 degC. No
  value above 90 degC is extrapolated.
- The flux of a dual active bridge with the series inductance split unevenly
  between the two sides, or with a voltage ratio other than 1, has three
  slopes. The table holds no such waveform: not covered.
- At 100 kHz the table reaches the design flux amplitude only at 0 and 15 A/m
  of DC bias. How much DC bias a real converter has is not addressed.
- The design box holds 17 to 18 zero-bias triangular rows per temperature.
- Copper loss, leakage and temperature rise come from the design tool
  unchanged; they are unvalidated analytical estimates.
- Reference read from the table by local regression: scatter about the fit at
  most 1.3 % rms, change on halving the window at most 0.6 %.
- Tool behaviour noted in passing: 469 development rows of N87 just below
  50.02 kHz fall outside the frequency range of the MagNet-fit sets and are
  evaluated by the tool with a different shipped set or an interpolation
  towards the 100 degC set (`results/map_dev_sets_used.json`).
- That Steinmetz-type models err under non-sinusoidal flux and bias is known.
  New here is only the size for this tool, material and design, and that it
  does not move this design.

## What would change the conclusion

A measurement on the wound E core that falls outside the bands of
[HARDWARE-STAGE.md](HARDWARE-STAGE.md); DC bias of 15 A/m or more in the real
converter; a design that integrates the leakage (dwell) or runs the core cold;
loss data above 90 degC that depart from the 90 degC values.

## Reproduce

```
python -m venv .venv && .venv/bin/python -m pip install -r src/requirements.lock
.venv/bin/python src/run_all.py        # every number and figure, about one minute
.venv/bin/python -m pytest tests       # the same command on a small subset
```

Inputs, licences and checksums: [data/README.md](data/README.md) and
`results/MANIFEST.json`. Pre-registration and its dated deviations:
[PREREGISTRATION.md](PREREGISTRATION.md). Claims: [claims.md](claims.md).
Independent recomputation: [review/report.md](review/report.md). Run log:
`results/run-log.txt`.

## Reviewed by a human

Nothing yet. The builder and the checker are AI agents; the owner has not
reviewed the code, the numbers or the text.
