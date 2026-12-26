# Data used by topic 002

Nothing in this folder is third-party data. The topic redistributes no device
record; it reads them through the tools named below and cites them.

| Data | Source | Version, commit | Licence or rights | Checksum | How it is used |
| --- | --- | --- | --- | --- | --- |
| Converter parameters of the reference design (800 V, 400 V, 100 kHz, turns ratio 2, 35 µH, 200 ns dead time; magnetising inductance 5.18 mH from the window FEM, placeholder 1 mH; devices C4MS047120K and C3M0025065K) | AIPE-Workflows, `examples/dab-10kw/specification.yaml`, `level2-circuit-spec.yaml`, `README.md` | v0.5.1, `e0d11fb5dc48f56d6843c7e042d74b1f6ca423d8` | MIT | n/a (values stated in `src/analysis.py`, `BASE`) | Model inputs |
| Publisher's statements on a 10 kW design of the same kind | AIPE-Workflows, `examples/dab-10kw/references/tida-010054-fact-sheet.md` | v0.5.1 | AIPE's own fact sheet; the statements are the publisher's | n/a | External anchor (`results/external_anchor.json`) |
| Output-capacitance scalars of the two devices: C_oss, E_oss, Co(er), Co(tr) | AIPE Semiconductor Database, records `datasheet_wolfspeed_c4ms047120k` and `datasheet_wolfspeed_c3m0025065k` (datasheet tier, machine-transcribed, not reviewed by a person) | v3.6.0, `1976a274344c327bd32c5ab85df8054ec7dc388b`; release asset `aipe-semiconductor-data-3.6.0.zip` | The database marks the datasheet tier as rights not established (the manufacturer's terms restrict reuse, no consent obtained). The values are from Wolfspeed datasheets; the repository owner determined on 2026-12-08 that Wolfspeed data may be redistributed, and the eight cited scalars are kept on that determination. Not redistributed here as a data set | asset SHA-256 `578a7a58bb503b74e8473c0f0f24f9d762fbeb5433fdd4fa3c2b38874491aa38` | Read through `aipe_devices.api.Database` at run time (`data/fetch_data.sh`). The eight scalars the result needs are cited with their record ids in `results/device_scalars.json`; no curve and no table is copied |
| Conduction and switching-loss model data of the two devices | AIPE Semiconductor Database, canonical records `wolfspeed_c4ms047120k`, `wolfspeed_c3m0025065k` (manufacturer model data) | v3.6.0 | Redistribution on the repository owner's determination recorded in the database; not copied here | bundled in the package | Evaluated through `aipe-devices switch-losses`; only the resulting losses appear in `results/efficiency.csv` |
| Analytical model and Level 2 circuit generator | AIPE Electrical Design | v0.6.0, `31d76ee037376651ac481f7f40103d3864a9b8f2` | MIT | n/a | Criterion A, currents of criterion B, sanity anchors |

The database holds no output-capacitance curve for any device. The voltage
dependence used here is a law fitted to the four scalars per device
(`results/coss_fit.json`); it is this topic's own derived model and is
published under CC BY 4.0 like the other results.

Fetch: `sh data/fetch_data.sh`, then set `AIPE_DEVICES_DATA` as it prints.
Without the asset the code falls back to `results/device_scalars.json`.
