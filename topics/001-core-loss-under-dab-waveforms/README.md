# 001 Core loss under dual-active-bridge flux waveforms

State: started. No result yet.

## Question

How far are the core-loss models used in converter design (the Steinmetz
equation and its improved generalised form, iGSE) from measured loss under the
triangular and trapezoidal flux waveforms a dual active bridge produces, with
dwell time, temperature and DC bias; and does that error move the design of the
transformer of the 10 kW reference converter (core, turns, loss, temperature)?

## Why this topic

The AIPE magnetics design tool computes transformer core loss with iGSE and
declares that DC bias, minor loops and relaxation are not modelled and that no
experimental validation is bundled. The AIPE Magnetics Database holds measured
core-loss tables from an open data set for the same material and for waveforms
of this kind. The comparison has not been made for this design.

## What will be here

`PREREGISTRATION.md` before the first run; then code, results, figures, the
checker's report, the claims and the hardware stage, as laid out in the
repository's README.
