# Claims: 003 Voltage from Earth's rotation through its own field

Inputs as published in [1] of the README. "Device" means shell, leads and meter moving
together; "streaming" means material sliding through a magnetic shape at rest. Result
files are in `results/` unless another folder is named. No claim rests on a measurement by AIPE.

| Id | Claim | Evidence type | Tolerance | Result file | Commit | Checked by the checker |
| --- | --- | --- | --- | --- | --- | --- |
| C1 | Maxwell's theory with Ohm's law gives no steady voltage or current for the device. Largest value 3.5e-9 µV (route A) and 1.2e-5 µV (route B). By the registered rule the derivation of the published voltage is refuted; the measurement is not. | analysis, field simulation | threshold 0.14 µV | `q1_verdict.json`, `q1_route_a.json`, `review/results/route_b.json` | `350023b` | yes: route B is the checker's |
| C2 | The same solvers give −8.5965 mV and −8.5963 mV for streaming (closed form −8.5965 mV) and see a slip of 1e-4 as 0.86 µV. | analysis, field simulation | 1 % | `q1_verdict.json` | `350023b` | yes |
| C3 | In the device the diffusion term in the wall dies out; −∂B/∂t and ∇×(v×B) are 8.40 T/s each and cancel. | analysis, field simulation | below 1e-7 T/s at 50 µs | as C1 | `350023b` | yes |
| C4 | The device in motion and the device at rest in a uniform field v×B both give zero. | analysis, field simulation | 0.14 µV | as C1 | `350023b` | yes |
| C5 | Eq. (25) solves its equation inside the wall but does not match the field at the wall's surfaces; matched, the shift is worth 7e-5 µV, not 13.6 µV, and falls as 1/μ_r from about μ_r 100 upward. | analysis | round-off about 1e-5 µV | `q1_route_a.json` | `350023b` | not by the checker; the planning agent found 7.4 to 7.9e-5 µV with its own code |
| C6 | Eq. (25) reproduced: −13.6 ± 7.0 µV against −13.7 ± 7.2 µV published. | analysis | 0.2 µV | `anchor_eq25.json` | `350023b` | not by the checker; planning agent −13.6 µV |
| C7 | The open data hold a reversing voltage of 16.7 µV, 95 % interval 14.0 to 19.0. | comparison with open measurements | interval | `q2_refit.json` | `350023b` | pending; planning agent 16.6 µV |
| C8 | The solid cylinder is not at zero at 90° (−6.5 µV, −13.7 to −2.6) and 270° (−9.0 µV, −12.5 to −5.2); its reversing part is −0.2 µV (−4.2 to 2.5). | comparison with open measurements | interval | `q2_refit.json` | `350023b` | pending; planning agent −6.0 and −8.8 µV |
| C9 | Voltage over current gives 1063 Ω from the slopes and 752 Ω from the reversing parts, ratio 1.41 (1.10 to 1.78). | comparison with open measurements | interval | `q2_refit.json` | `350023b` | pending; planning agent 1063 and 755 Ω |
| C10 | In the deposited file of Fig. 5 the 31 currents and errors at 270° equal those at 90°. | comparison of open data | exact | `q2_duplicates.json` | `350023b` | pending; planning agent confirmed on its own download |
| C11 | Of twelve error mechanisms none is sufficient or possible by the registered rule; ten are excluded in the ranges assumed, two undetermined: a probe reading partly air (passes at base ranges when probe coupling differs between the two pieces) and an uneven Seebeck coefficient with a local spot (passes only with doubled ranges). | analysis | depends on assumed ranges | `q2_mill.json` | `350023b` | pending |
| C12 | Eq. (25) gives 11.5 µV with the axis level north-south and 1.4 µV inclined 32.5° east-west; a vertical temperature gradient does the reverse. | analysis | 5 to 95 % ranges in the file; field along the axis and end effects left out | `hardware_predictions.csv` | `350023b` | pending; planning agent 1.1 to 1.4 µV |
| C13 | At matched load the published values give 0.11 pW; eq. (25) at Reynolds number 1 gives at most 2 mW/m³ in the cases computed. | analysis | order of magnitude | `power.json` | `350023b` | pending |

Evidence types: analysis; field simulation; comparison with open measurements
(Zenodo record 14676436, by the authors of the paper).

## Validity envelope

Steady state; speeds far below that of light; Ohm's law; field uniform over the device
and constant in the laboratory. Numbers for the published shell. Included: diffusion,
transient, net and circulating currents, meter load. Left out of the calculation, but
covered by the proof: finite length, rotation, settled hysteresis. Left out of both:
sources other than the electric field, treated in Q2.

## What would change the conclusion

- Q1: an error in Ohm's law or Faraday's law for ferrite at rest, or a solver that
  keeps a steady current with a uniform field.
- Q2: single-run data with times; measured coupling of probes and clips; the pair of
  positions H1 and H2 of the hardware stage.

## What a human has and has not reviewed

Nothing. The planning agent recomputed C5 to C10 with its own code.
