# Hardware stage (to be validated): <topic>

Nothing in this topic has been built or measured by AIPE. This file hands the
open part over. One row per prediction; rows are ordered so that the cheapest
decisive experiment comes first. The fields are the ones the AIPE website's
research page takes (`hardware_stage` in the page's front matter), so a row can
be copied there unchanged.

## Rows

For each prediction:

- **id:** `H1`, `H2`, ...
- **prediction:** one sentence a measurement can confirm or refute.
- **quantity:** what is measured.
- **operating_point:** voltages, power, frequency, temperature, modulation.
- **predicted:** `value`, `low`, `high`, `unit`, and `dominated_by` (what
  dominates the width of the band). `low <= value <= high`, and the band is
  wider than zero.
- **build:** what must be built or bought; design files by commit; modulation
  and control settings.
- **measurement:** the method, in one sentence (for example two-winding B-H
  loop, calorimetry, drain-voltage waveform at the switching instant).
- **instrument:** `class`, and `requirement` (the accuracy or bandwidth needed,
  and why that is enough to resolve the effect).
- **criterion:** `confirmed` (inside the band), `refuted` (outside it),
  `inconclusive` (measurement uncertainty wider than the band), written now.

A row without a number, an instrument and a criterion is removed.

## Test matrix and practicalities

For the rows together: points, repeats, temperatures; nuisance variables to
control (probe deskew, dead-time tolerance, and the like); rough cost and time;
safety notes.

## Returning results

The file format measured results come back in, and the command that reruns the
comparison with them.
