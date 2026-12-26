# Figures for the website page of topic 002

To be drawn by the website in its own style from the result files of this repository
(https://github.com/FulongLi/AIPE-Research/tree/ddd61124f54d70624c5dadfba63031ceb5efdcb4/topics/002-dab-soft-switching-range/results). The repository's own versions are in `figures/`.

| No. | Finding the title should state | Result file | Rows to select | x | y | Series | Kind of result (caption) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | With the 200 ns dead time the leading bridge is soft only to the right of a line that reaches 5.2 kW at 400 V; the current-direction rule puts the line at no load there | `results/boundaries.csv` | all 21 rows (`v2_V` 350 to 450 in 5 V steps); a value of `inf` means not soft up to 10 kW and is drawn at the right edge; 100 means soft down to the lowest power of the plane | boundary power, kW (columns below, divided by 1000) | `v2_V` | four lines: `A_bridge1_W` (current direction, the tool), `B1_bridge1_W` (inductor energy against four times E_oss), `B2_bridge1_W` (inductor energy against charge work), `C_bridge1_W` (charge within the dead time, solved); soft-switched to the right of each line | model result for the 800 V bridge, power flow port 1 to port 2, 800 V, 100 kHz, 200 ns dead time; not a measurement |
| 2 | At 400 V the leading bridge stays soft down to 2.2 kW with a 100 ns dead time and only down to 5.2 kW with 200 ns | `results/sensitivities.csv` | `name` equal to `baseline` (200 ns) or starting with `dead_time_ns=` and containing no `_and_` (50, 75, 100, 125, 150, 300, 400 ns) | dead time, ns (from `name`; `baseline` is 200) | `boundary1_400V_W` divided by 1000, kW (`inf` drawn at 10 kW as "not soft up to rated power") | one line for the 800 V bridge at 400 V; optionally `boundary2_400V_W` as a second line for the 400 V bridge | model result (sensitivity grid: port-2 voltage in 10 V steps, commanded phase shift in 0.5 degree steps); not a measurement |

The comparison with the checker's circuit simulation and the waveform panel are in the repository's `figures/` and are not carried by the page.
