# Rules for research in this repository

These rules bind every agent that works here. They exist so that a result can be
trusted by someone who was not there when it was made.

## 1. Before the first run

Write `PREREGISTRATION.md` and commit it before any result exists:

- the question, and the hypothesis if there is one;
- the metric and how it is computed;
- the baseline, and how much tuning it gets (a baseline gets the same budget as
  the method it is compared with);
- which data are held out, and that they are touched once;
- the thresholds: what outcome counts as confirmed, refuted or inconclusive.

Later changes are added as dated entries under "Deviations", never by rewriting.

## 2. Builder and checker

- The agent that builds a result does not check it. A separate checker, in a
  fresh context, receives the claim and the raw inputs, recomputes the headline
  numbers by another route (other code, and where possible another tool or a
  closed form), and writes `review/report.md`.
- The checker does not edit the builder's files. Disagreements are published in
  the report, with both numbers.
- A cross-check between an analytical model and a circuit netlist counts only if
  the two were not written from the same parameter file by the same agent.

## 3. Numbers

- Every number in a topic page comes from a file in `results/` that
  `src/` produces with one command. Nothing is typed in by hand.
- Stochastic results: at least five seeds, ten where optimisers are compared;
  report median and range.
- Deterministic simulations: state the time step or mesh, and show that halving
  it does not change the result beyond the stated tolerance.
- Every effect has a size and an uncertainty. A difference inside the
  uncertainty is reported as no difference.
- Before any new claim, reproduce one known value (a published figure, a
  datasheet point, a closed form) and record it as the sanity anchor.

## 4. Data and sources

- Use data only under a licence that allows the use. Record source, version or
  commit, licence and checksum in `data/README.md`. Redistribute only what the
  licence allows; otherwise provide a fetch script.
- Manufacturer data: no datasheet values, curves or tables are copied into this
  repository beyond what the AIPE Semiconductor Database already publishes under
  its stated rights; cite its record and tag.
- No text, figure or table is taken from a paper, a textbook or a standard.
- A reference is listed only if the checker opened it and it says what it is
  cited for. An unverifiable reference is removed, not marked.
- Do not bypass logins, paywalls or bot protection. Do not contact anyone.

## 5. Claims

- `claims.md` lists every claim with an id, its evidence type (analysis,
  circuit simulation, field simulation, comparison with open measurements), its
  tolerance, the result file and the commit.
- Wording follows the evidence: "the model predicts", "the simulation shows",
  "open measurements by <source> agree within x". "Validated" is not used
  without measurements, and never for AIPE's own hardware, because there is none.
- State the validity envelope: operating range, frequencies, what is included
  and what is left out.
- Say what would change the conclusion.

## 6. The hardware stage

`HARDWARE-STAGE.md` is a hand-over, not a wish list. Each row has:

- the prediction: id, quantity, operating point, predicted value with an
  uncertainty band, and what dominates the band;
- what must be built or measured, with the design files it refers to by commit;
- the measurement: method, instrument class, and the accuracy or bandwidth it
  needs; check that the measurement can resolve the effect at all;
- the acceptance criterion, written now: confirmed inside the band, refuted
  outside, inconclusive if the measurement uncertainty exceeds the band;
- rows ordered so that the cheapest decisive experiment comes first;
- the format in which measured results come back, and the script that reruns the
  comparison with them.

A row without a number, an instrument and a criterion is removed.

## 7. Outcomes

- A negative result is a result and is published as one.
- A topic ends as: software stage complete (hardware open), refuted, or closed
  as inconclusive (data inadequate, baseline not reproducible, or already
  answered). Each topic is time-boxed; if nothing decisive emerges it is closed
  and says why.

## 8. Housekeeping

- English in the repository. Figures in the AIPE figure style: light background,
  series colours `#1f6f9c`, `#c8641e`, `#2e9463`, `#8a5fb5` in that order, text
  never in a series colour, the title states the finding, the caption says what
  kind of result it is.
- Published with every result: code at a commit, data with checksums and
  licence, a locked environment with tool versions, one reproduce command, raw
  outputs, run logs, and what a human has and has not reviewed.
- No person's name other than the repository owner's in commits or text. No
  model identifier anywhere. No secrets.
- Do not rewrite history. Do not delete another topic's files.
