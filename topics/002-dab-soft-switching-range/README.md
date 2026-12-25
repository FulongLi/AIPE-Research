# 002 Soft-switching range of the 10 kW dual active bridge

State: started. No result yet.

## Question

For the 10 kW, 800 V to 400 V, 100 kHz dual active bridge of the AIPE reference
design under single-phase-shift modulation: where on the plane of power and
port-2 voltage does each bridge lose zero-voltage switching once the charge of
the device output capacitance and the dead time are counted, and how far is
that boundary from the current-direction condition the design tools use?

## Why this topic

The AIPE electrical design tool states that its zero-voltage-switching results
are necessary current-direction conditions and not a charge-based check; the
loss evaluation of the AIPE Semiconductor Database takes the turn-on loss under
zero-voltage switching as zero by assumption. The boundary decides light-load
efficiency and the choice of series inductance, turns ratio and dead time.

## What will be here

`PREREGISTRATION.md` before the first run; then code, results, figures, the
checker's report, the claims and the hardware stage, as laid out in the
repository's README.
