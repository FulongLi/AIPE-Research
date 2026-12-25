# Figures for the website page of topic 001

To be drawn by the website in its own style from the result files of this repository
(https://github.com/FulongLi/AIPE-Research/tree/9a6c9546a75971d67a5f3fe10da57826f1aa9511/topics/001-core-loss-under-dab-waveforms/results). The repository's own versions are in `figures/`.

| No. | Finding the title should state | Result file | Rows to select | x | y | Series | Kind of result (caption) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | At the design point iGSE overestimates the measured loss when the core is cold and is close when it is hot | `results/design_fixed_published.csv` | `v2_V == 400`, `T_degC <= 90`, `measured_covered` true, `dwell_fraction` in 0, 0.125, 0.2, 0.4 | `T_degC` | `e_tool` (times 100, %) | one line per `dwell_fraction` (0 = 50 % triangle, the reference design) | comparison of the design tool's model with open measurements (Princeton MagNet, N87 toroid), 100 kHz, 0.146 T, zero DC bias |
| 2 | DC bias is not in the model: the error grows with the bias field | `results/map_heldout_by_bias.csv` | `material == N87`, `model == M2`, `wclass == "triangular 50 %"`, `Bband == "0.03-0.1 T"`, `n >= 20` | `Hband` (A/m) | `median_e` (times 100, %) | one line per `T` (degC) | comparison with open measurements, held-out band 85 to 120 kHz |
| 3 | iGSE falls behind the measured loss as the flux dwells | `results/map_heldout_by_waveform_T.csv` | `material == N87`, `model == M2`, `n >= 20`, `wclass` in "triangular 50 %" (dwell 0) and "trapezoidal dwell 0.2 / 0.4 / 0.6 / 0.8" | dwell fraction from `wclass` | `median_e` (times 100, %) | one line per `T` (degC) | comparison with open measurements, held-out band, zero bias, all flux amplitudes |

If only two figures are carried, take 1 and 2: the reference design has no dwell. The bar chart of the correction
(`results/correction_heldout.csv`, columns `median_abs_e_uncorrected`, `median_abs_e_baseline`, `median_abs_e_corrected` by `region`
for `material == N87`) can replace figure 3 where the page discusses the correction.
