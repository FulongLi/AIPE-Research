# Figures for the website page of topic 001

To be drawn by the website in its own style from the result files of this repository
(https://github.com/FulongLi/AIPE-Research/tree/9a6c9546a75971d67a5f3fe10da57826f1aa9511/topics/001-core-loss-under-dab-waveforms/results). The repository's own versions are in `figures/`.

| No. | Finding the title should state | Result file | Rows to select | x | y | Series | Kind of result (caption) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | At the design point iGSE overestimates the measured loss when the core is cold and is close when it is hot | `results/design_fixed_published.csv` | `v2_V == 400`, `T_degC <= 90`, `measured_covered` true, `dwell_fraction` in 0, 0.125, 0.2, 0.4 | `T_degC` | `e_tool` (times 100, %) | one line per `dwell_fraction` (0 = 50 % triangle, the reference design) | comparison of the design tool's model with open measurements (Princeton MagNet, N87 toroid), 100 kHz, 0.146 T, zero DC bias |
| 2 | A DC field of 15 A/m raises the measured loss at the design point by 13 % to 23 % | `results/design_bias_sensitivity.csv` | `covered` true (only 15 A/m is; 30 and 45 A/m are not covered at the design flux and should be shown as such) | `T_degC` | `measured_ratio_to_zero_bias` (the model's value is 1 at every temperature) | one series, with the line at 1 for the model | open measurements (Princeton MagNet, N87 toroid) read at 100 kHz, 0.146 T, 50 % triangle |

The dwell figure and the bar chart of the correction are in the repository's `figures/` and are not carried by the page.
