# 002 Soft-switching range of the 10 kW dual active bridge

State: software stage complete (hardware open). Nothing has been built or
measured; every result below is a model or a circuit-simulation result.

## Question

For the 10 kW, 800 V to 400 V, 100 kHz dual active bridge of the AIPE reference
design under single-phase-shift modulation: where on the plane of power and
port-2 voltage does each bridge lose zero-voltage switching once the charge of
the device output capacitance and the dead time are counted, and how far is
that boundary from the current-direction condition the design tools use?

## Finding

With the reference design's 200 ns dead time the model predicts that all eight
switches are soft-switched over 38 % of the plane (100 W to 10 kW, 350 V to
450 V; band 30 % to 48 %), where the current-direction rule of the design tool
gives 74 %. At 400 V the 800 V bridge, which leads, is soft only above 5.2 kW
(band 3.3 kW to 6.5 kW); the rule sees soft switching down to zero power, and
the two energy criteria put the boundary at 1.9 kW and 2.5 kW. At 350 V the
400 V bridge is hard below 5.9 kW (rule: 4.5 kW); at 450 V the 800 V bridge is
not soft anywhere up to rated power (rule: soft above 5.4 kW).

![Soft-switching map under the three criteria](figures/fig1_soft_switching_map.png)

*Model result: time-domain solution of the dead-time interval with a
capacitance law fitted to four datasheet scalars per device. Not a
measurement.*

That zero-voltage switching needs charge and not only the right current
direction is textbook knowledge. What the map adds for this design is that the
dead time, more than the charge, sets the boundary. Below the boundary the
leading bridge does complete its transition, but the series current then
reverses inside the dead time and the bridge voltage falls back before the
gate turns on. With 100 ns instead of 200 ns the boundary at 400 V drops to
2.2 kW and the soft share of the plane rises to 54 %; 300 ns gives 8.5 kW and
20 %.

![Boundary against dead time, and the mechanism](figures/fig2_dead_time.png)

*Model result (criterion C), sensitivity grid.*

A switched circuit written independently by the checker (ngspice, its own
capacitance law) gives the same drain voltages at turn-on on the 36
pre-registered points: all points of the 800 V bridge and 97 % of the 400 V
bridge within 10 % of the bus voltage, power within 0.7 % of rated power.

![Model against the independent circuit simulation](figures/fig3_circuit_confirmation.png)

*Comparison of a model with a circuit simulation. Both leave out the same
parasitics; this is not a validation.*

## What it means for the design

- **Loss at light load.** At 400 V the capacitive energy lost at turn-on is
  19.7 W at 1 kW, 27.2 W at 2 kW and 15.7 W at 3 kW, where the tool chain
  assumes none. The estimated efficiency drops by 1.8, 1.3 and 0.5 percentage
  points there (an estimate: the other losses are the tool chain's, and the
  series inductor is not in them).
- **Dead time first.** 75 ns to 125 ns is the best fixed value for this design;
  200 ns was taken over from a published design with other voltages. A dead
  time that follows the current would do better still and is not studied here.
- **Series inductance and turns ratio trade, they do not solve.** 50 µH
  lowers the 400 V boundary to 3.3 kW (57 % soft); a turns ratio away from 2
  only moves the hard region from one voltage extreme to the other (19 % to
  44 %). A magnetising inductance of 1 mH on the bridge-1 side together with
  100 ns gives the largest share found, 60 %.
- **Single phase shift cannot hold soft switching over 350 V to 450 V.** No
  setting explored comes near the full plane; at the voltage extremes one
  bridge stays hard to about half load or beyond. Modulation with more degrees
  of freedom (extended, dual, triple phase shift) is the next topic and is not
  entered here.
- **For the tools.** The Level 2 circuit of `aipe-electrical` v0.6.0 shows the
  same fall-back in its waveforms (275 V at one point), but its summary value
  for the drain voltage before turn-on reads about 1 V there, because it
  samples after the channel has begun to conduct.

## Limits

- The device database holds no capacitance curve. The voltage dependence is a
  law fitted to four scalars per device (machine-transcribed, unreviewed);
  the charge at the nominal bus voltages is data, the rest is model.
- The model and both circuits leave out the same things: channel dynamics,
  common-source and loop inductance, gate-drive delay spread, transformer and
  layout capacitance (a lumped 100 pF per node is in the band), reverse
  recovery, temperature. Their agreement says nothing about these.
- The boundary depends on the effective dead time at the devices, which the
  gate driver and the device shift by an amount no source here states;
  ±20 ns moves the 400 V boundary by about ∓0.7 kW.
- Loss numbers count the capacitive energy only; the efficiency figures are
  estimates.
- The map is drawn against transferred power. Against the commanded phase
  shift the power has dead bands and jumps wherever a bridge is hard-switched
  (the effective phase shifts by up to the dead time); a controller sees those.
- An external anchor exists only as a publisher's statement (a 10 kW design of
  the same kind hard-switches its port-2 bridge at 800 V, 450 V, 6.5 A); the
  model agrees with it, which is weak support.

## Files

| File | Content |
| --- | --- |
| [PREREGISTRATION.md](PREREGISTRATION.md) | Question, criteria, thresholds, committed first (`76392a0`); deviations dated |
| [claims.md](claims.md) | Every claim with evidence type, tolerance, result file and commit |
| [HARDWARE-STAGE.md](HARDWARE-STAGE.md) | Predictions with bands, the measurements that test them, acceptance criteria |
| [review/report.md](review/report.md) | The checker's independent recomputation: no disagreement beyond tolerance; its qualifications are in `claims.md` |
| `results/` | Result files with `SHA256SUMS`; `environment.json` |
| `data/README.md` | Sources, versions, rights; `data/fetch_data.sh` |

## Reproduce

    python -m venv .venv && . .venv/bin/activate
    pip install -r requirements.lock            # ngspice 42 from the system packages
    sh data/fetch_data.sh                       # prints the AIPE_DEVICES_DATA line to export
    python src/run_all.py                       # about 25 minutes on four cores
    python -m pytest tests -q                   # subset, about two minutes

Without ngspice the two circuit parts are skipped and say so; without the data
asset the cached scalars in `results/device_scalars.json` are used.

No person has reviewed this topic. The checker is an automated agent in a
separate context.
