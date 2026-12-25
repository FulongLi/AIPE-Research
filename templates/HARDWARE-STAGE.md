# Hardware stage (to be validated): <topic>

Nothing in this topic has been built or measured by AIPE. This file hands the
open part over. Rows are ordered so that the cheapest decisive experiment comes
first.

## Predictions to test

| Id | Quantity | Operating point | Predicted value | Band | What dominates the band |
| --- | --- | --- | --- | --- | --- |

## Experiments

For each experiment:

- **Tests:** prediction ids.
- **Device under test:** what must be built or bought; design files by commit;
  modulation and control settings.
- **Measurement:** method; instrument class; accuracy or bandwidth needed; why
  that is enough to resolve the effect.
- **Test matrix:** points, repeats, temperatures; nuisance variables to control
  (probe deskew, dead-time tolerance, and the like).
- **Acceptance criterion:** confirmed if inside the band; refuted if outside;
  inconclusive if the measurement uncertainty exceeds the band.
- **Rough cost and time, and safety notes.**

## Returning results

The file format measured results come back in, and the command that reruns the
comparison with them.
