# Figures for the website page of topic 003

To be drawn by the website in its own style from
https://github.com/FulongLi/AIPE-Research/tree/d081ec60bffebe88c4e848c8fa6b1ff735659dce/topics/003-earth-rotation-emf . The repository's own versions are in `figures/`.

| No. | Finding the title should state | Result file | What to select | x | y | Kind of result (caption) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | The voltage follows the slip between material and magnetic shape; the device has none | `results/q1_route_a.json`, `review/results/route_b.json` | route A: `cases` `streaming/open/undisturbed` (slip 1) and `controls` `slip_1e-03_V` to `slip_1e-05_V`; route B: jobs `streaming`, `slip1e-3`, `slip1e-4`, case `uniform/open`; both axes logarithmic; lines at 17.3 µV and 0.14 µV | slip | absolute voltage, µV | calculation; not a measurement. Say in words that the device has slip 0 and voltage zero |
| 2 | The data hold the published signal; the solid rod is off zero at 90° and 270° | `results/q2_refit.json` | `shell_voltage`, `solid_voltage`, `shell_voltage_site_B`: `fit` `offset_0`, `_90`, `_180`, `_270`, `reversing_o`, with `interval_95` | orientation | µV | refit of open measurements by the authors, doi 10.5281/zenodo.14676436, CC BY 4.0 |
| 3 | Several errors are large enough; ten of twelve cannot give the whole pattern, two remain open | `results/q2_mill.json` | per mechanism `size_of_reversing_part_uV_50_95_max` and `A.verdict` | µV, logarithmic | mechanism | model with assumed ranges |
