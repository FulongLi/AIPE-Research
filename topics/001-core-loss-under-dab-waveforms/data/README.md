# Data of topic 001

No measured data are stored in this repository. `src/run_all.py` fetches every
table at run time from the pinned package `aipe-magnetics-database==0.5.0`
(CLI `aipe-magnetics-db measurements table <record> --csv <file>`) into
`data/cache/` (ignored by git) and `results/MANIFEST.json` records the checksums
of what was read. The values below are copied from that manifest by
`src/stages.py` output; to refresh them rerun the command.

Source of all ten tables: Princeton MagNet, packaged scalar core-loss
databases, repository `PrincetonUniversity/magnet`, commit
`8a6892e91ac622e42f8b9182a6dfe9094ceea97a`, licence MIT as recorded by the AIPE
Magnetics Database (record field `license`, evidence
`evidence.princeton-magnet-source`). The database marks the records as
third-party and unreviewed by AIPE and flags small negative DC-bias values.
One toroid specimen per material; for N87: R34.0 x 20.5 x 12.5, 5 : 5 turns,
two-winding method in an oil bath (record field `properties.specimen`,
`properties.instrument`).

| Material | Record | Rows | Licence | Upstream file | Upstream SHA-256 | Database table SHA-256 | Exported CSV SHA-256 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3C90 | `measurement.princeton-magnet-3c90-core-loss` | 108494 | MIT | `src/magnet/data/3C90_database.h5` | `421d9fd33e4c1626dd3a22ca26755b2b98a98f4175f44df2622d7ead8d5417f2` | `4cfbc9ec256021b8fb7e14a5c214998e800117b3d09ff547fa8c510aa96c3be1` | `2c2bdad30dabae61c76895aa6fcfcab065e09ff8ec6b9b7325424a71d1a6e574` |
| 3C94 | `measurement.princeton-magnet-3c94-core-loss` | 113691 | MIT | `src/magnet/data/3C94_database.h5` | `7859a037a0d1225e3d60c61d285c506445b32fbcf642309a5fd18f07c71fdbd5` | `e15f7499785ff442028a09e7b66bd627c256ba181dcab877591ebf5853864845` | `dba270a7efc17c7b7e8b278014f7b1d303cbc66c8b9578a8534651b931144cc1` |
| 3E6 | `measurement.princeton-magnet-3e6-core-loss` | 6996 | MIT | `src/magnet/data/3E6_database.h5` | `7198d2cfddde46f50e85a9d2e320b402b6322677632ff3697f8916e497e47921` | `2bcdc7820ff2391df8ca6aabaff17a6e3a965104e4391ee962a9a2bc63214bd8` | `c8202a784fb41f093e3cf82c9ed1e45c032e36dc181a2b9fa9d10652b66f3864` |
| 3F4 | `measurement.princeton-magnet-3f4-core-loss` | 50630 | MIT | `src/magnet/data/3F4_database.h5` | `bc166e60edf37150d30224f785378c0f1b0160f580402f447cd770617ee20de5` | `4ae599674de82b4c594094f63d50199def148012b3a8597058a02bdef30d6ab3` | `4f3d54dc24fd5ac1c57cacf8d514038d6cad7c10370cf85bc90b3ab13956a20b` |
| 77 | `measurement.princeton-magnet-77-core-loss` | 29986 | MIT | `src/magnet/data/77_database.h5` | `7e2a9044b92ab6ebea40fa971747a3b3af491c8f7f66c030e53f5e85ee099a39` | `52bb02d06d8d926017ed25cf1662602082ad01beec7a382aa346afcabb9b47a8` | `edfddb62dd6fe5d775826f0549c4e58285794145dbc25c718d2119ace147d00f` |
| 78 | `measurement.princeton-magnet-78-core-loss` | 24091 | MIT | `src/magnet/data/78_database.h5` | `160643789e6d210cacbe60364ab64a1decab87f5ab321e6cc1d9f083a9434fcd` | `7396ddfd1995082bbed149b2c758c732ea802cc5f28f08fb0962849bd39aea90` | `2efbb5fd279afb2d9be69aff0871b4fead5d23bc3a51f4be391955e993119e0f` |
| N27 | `measurement.princeton-magnet-n27-core-loss` | 42948 | MIT | `src/magnet/data/N27_database.h5` | `1fbfe3e94511c70c5c95a3d9bb768d91040321685c6b3cb8e8bd24e3305093c8` | `63eb5bf278f4f5e320c9ba9b1acbd6975a65a2415ad0f84dd3474b82c82e53de` | `d10d1eacb7f200c99734ce7c96bcdcf22212594c31e3c59449015fd3b4558bfb` |
| N30 | `measurement.princeton-magnet-n30-core-loss` | 14134 | MIT | `src/magnet/data/N30_database.h5` | `f41f08b0516e8bff35968b6b5e0d6730ed713400dd06bdf784e7a09fb8d41b02` | `500969beb97cc9758ed409c699df447acf63106f4ca8455e961254c80b5fb4c7` | `77ecfc4bc61ea48872ec403e08d78228fd849f267c260357452adcbb7e66e704` |
| N49 | `measurement.princeton-magnet-n49-core-loss` | 41168 | MIT | `src/magnet/data/N49_database.h5` | `860319862452636277260a83f214179f4b964b431b63b9f7d630eb312f1c3f82` | `fe692f49359b79d0992481c7a848526df49839db245eece8048671b123dc612c` | `6d784d1ad7f6efd1bbe74390a96201f4ec339e997811dc07726d5ae42d20c4e1` |
| N87 | `measurement.princeton-magnet-n87-core-loss` | 142871 | MIT | `src/magnet/data/N87_database.h5` | `263c0087f6f43ccfd1b338d105abb6b9432be2cb85c59528539317f99b25bd63` | `e8057e48f04cf6dfa3784609b29bdbf75a605d5960e6e62f85bb0000159d5753` | `db6a18450b6a5ab1f298f9acb885e67997b4b174a564223303c2b1d87107a58c` |

Other inputs, read at run time and not copied:

| Input | Source | Version |
| --- | --- | --- |
| Steinmetz parameter sets (`set.magnet-fit-*`, `set.tdk-datasheet-fit-n87-100c`, `set.muhlethaler-2012-n87-25c`) and the core catalogue | AIPE Magnetics Database 0.5.0 through AIPE Magnetics Design 0.8.0 | tags `v0.5.0`, `v0.8.0` (commit `ee9d704fedd62c19c558dadad657d865688e4b20`) |
| DAB operating point and Component Stress document | AIPE Electrical Design 0.6.0, `aipe-electrical dab-sps stress` | tag `v0.6.0` (commit `31d76ee037376651ac481f7f40103d3864a9b8f2`) |
| Published reference design (values compared in `results/anchors.json`) | AIPE-Workflows `examples/dab-10kw/results-linux/tasks/magnetics-transformer-design/magnetics-design-result.json` | tag `v0.5.1` (commit `e0d11fb5dc48f56d6843c7e042d74b1f6ca423d8`) |

The N87 100 degC parameter set is a fit to a manufacturer datasheet made by the
AIPE Magnetics Database. Its parameters are not stored here; only loss values
computed with it appear in `results/`.

Tool commands were taken from the AIPE Registry (tag `v0.4.1`, commit
`6117678404e4c46db910cd413f0ba8e4c803175b`).
