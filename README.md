# AIPE-Research

Self-directed research of AIPE Labs (AI for Power Engineering), centred on power
electronics. Each topic is one research question, carried as far as software can
take it: analysis, models, simulation, algorithms and design automation. What
needs hardware is written at the end of the topic as a hand-over: predictions
with numbers, the measurement that would test each, and the criterion that
decides.

The work is done by AI agents under the rules in [AGENTS.md](AGENTS.md). Results
appear on the AIPE website under Research (AIPE Frontiers) only with the
evidence this repository holds for them.

## Topics

| No. | Topic | Question | State |
| --- | --- | --- | --- |
| 001 | [Core loss under dual-active-bridge flux waveforms](topics/001-core-loss-under-dab-waveforms/) | How far are the core-loss models used in design from measured loss under the flux waveforms a dual active bridge produces, and does the error move the design? | software stage complete, hardware open. Compared with open measurements (one toroid per material): the error does not move the reference design at 90 °C; the model reads 38 % high on a cold core and has no term for DC bias. |
| 002 | [Soft-switching range of the 10 kW dual active bridge](topics/002-dab-soft-switching-range/) | Where does each bridge lose zero-voltage switching once output-capacitance charge and dead time are counted, and how far is that from the current-direction condition? | software stage complete, hardware open. Model result, confirmed by an independent circuit simulation: with the 200 ns dead time the 800 V bridge is soft-switched only above 5.2 kW at 400 V; all eight switches are soft over 38 % of the operating plane, where the current-direction rule says 74 %. |

## How a topic is laid out

```
topics/NNN-short-name/
  README.md            the topic page: question, finding, figures, limits
  PREREGISTRATION.md   question, metric, baseline, held-out data and thresholds, committed before the first run
  claims.md            every claim with its evidence type, tolerance, artefact and commit
  HARDWARE-STAGE.md    the hand-over: predictions and the measurements that would test them
  src/                 code; one command reproduces every number and figure
  data/                inputs the topic may redistribute, with source and licence; otherwise a fetch script
  results/             result files the figures are drawn from, with checksums
  figures/             figures, generated
  review/              the checker's independent recomputation and its report
```

Templates are in [templates/](templates/).

## Licences

- Code: MIT ([LICENSE](LICENSE)).
- AIPE's own results, figures and text: CC BY 4.0 ([LICENSE-DATA.md](LICENSE-DATA.md)).
- Third-party data keep their source's licence and terms. A topic names the
  source and licence of every data set it uses and redistributes only what that
  licence allows.
- The name AIPE is not licensed.

## What this repository does not claim

Nothing here has been built or measured by AIPE. "Validated" is used only for a
comparison with measurements, and then says whose measurements they are. A
simulation result is called a simulation result.
