# Data used by topic 003

| Data | Source | Version | Licence | Checksum | Use |
| --- | --- | --- | --- | --- | --- |
| `dataset_Fig3.xlsx` to `dataset_Fig7.xlsx`: plotted points of the published figures | Zenodo record 14676436, doi [10.5281/zenodo.14676436](https://doi.org/10.5281/zenodo.14676436), "Experimental data for 'Experimental Demonstration of Electric Power Generation from Earth's Rotation Through Its Own Magnetic Field'", by the authors of the paper | published 2025-01-16, downloaded 2026-12-29 | CC BY 4.0; redistributed here unchanged | `SHA256SUMS`; the MD5 sums match the record | refit, `src/q2_refit.py` |
| Dimensions, material values, field, speed, procedure | Phys. Rev. Research 7, 013285 (2025), doi [10.1103/PhysRevResearch.7.013285](https://doi.org/10.1103/PhysRevResearch.7.013285) | version corrected 28 May 2025 | CC BY 4.0; values cited, no text, figure or table copied | n/a | inputs of `src/anchor_eq25.py`, `src/route_a.py`, `src/q2_mill.py` |

The files hold mean voltage or current per bin of temperature difference, and an
error. They do not hold readings per bin, run labels, dates, single temperatures, or
the mu-metal and cage runs.

**Fig. 5.** In the deposited file the 31 currents and errors at 270° and at 90° are
identical (`results/q2_duplicates.json`). The published figure shows two different
series. We left the 270° current series out.

Fig. 6 combines points of Fig. 3 and 4 and is not used.
