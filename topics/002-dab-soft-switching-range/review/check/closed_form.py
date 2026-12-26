#!/usr/bin/env python3
"""Checker's closed-form recomputation of the criteria that need no circuit (claims 5, 6, 7).

    python review/check/closed_form.py        (from the topic directory; writes review/results/check_closed_form.json)

Independent of the builder's code. Inputs: the reference-design parameters typed below from
AIPE-Workflows v0.5.1 examples/dab-10kw (specification.yaml and README reconcile table) and the device
scalars read through review/sim/devices.py.

Lossless single phase shift, primary-referred, d = n V2 / V1, w = 2 pi f:
  P    = V1 n V2 phi (pi - phi) / (pi w L)
  I1   = (pi V1 - (pi - 2 phi) n V2) / (2 w L)      series current at the bridge-1 instant, > 0 favourable
  I2   = (pi n V2 - (pi - 2 phi) V1) / (2 w L)      series current at the bridge-2 instant, > 0 favourable
  Im   = pi n V2 / (2 w Lm)                         peak magnetising current (Lm across the transformer
                                                    primary, i.e. across n v_cd); it peaks at the bridge-2
                                                    instant and adds to the current that bridge 2 commutates
  Ib2  = I2 + Im                                    (primary-referred). I1 is not changed by Lm.
Criteria (per bridge; all eight switches soft = both bridges):
  A   current direction:   I1 > 0, Ib2 > 0
  B1  stored energy:       L I^2 / 2 >= 4 Eoss(Vbus) of that bridge's device, and I > 0
  B2  charge work:         bridge 1 (its transition is opposed by n V2): L I1^2 / 2 >= 2 Q1(V1) n V2;
                           bridge 2 (assisted by V1): Ib2 > 0
Turn-on loss of one leg at residual voltage Vr (incoming device at Vr, the other at V - Vr):
  E_leg = Eoss(Vr) + V [Q(V) - Q(V - Vr)] - [Eoss(V) - Eoss(V - Vr)]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sim"))
import devices  # noqa: E402

V1, N, L, LM, F = 800.0, 2.0, 35e-6, 5.18e-3, 100e3
W = 2 * math.pi * F
P_MIN, P_MAX = 100.0, 10e3
OUT = Path(__file__).resolve().parents[1] / "results" / "check_closed_form.json"


def power(phi, v2):
    return V1 * N * v2 * phi * (math.pi - phi) / (math.pi * W * L)


def phi_of_power(p, v2):
    return brentq(lambda x: power(x, v2) - p, 0.0, math.pi / 2)


def currents(phi, v2):
    i1 = (math.pi * V1 - (math.pi - 2 * phi) * N * v2) / (2 * W * L)
    i2 = (math.pi * N * v2 - (math.pi - 2 * phi) * V1) / (2 * W * L)
    im = math.pi * N * v2 / (2 * W * LM)
    return i1, i2 + im


def margins(phi, v2, m1, m2):
    """> 0 means soft; dict criterion -> (bridge 1, bridge 2)."""
    i1, ib2 = currents(phi, v2)
    e = lambda i: 0.5 * L * i * abs(i)          # signed energy, negative for the wrong direction
    return {
        "A": (i1, ib2),
        "B1": (e(i1) - 4 * float(m1.e(V1)), e(ib2) - 4 * float(m2.e(v2))),
        "B2": (e(i1) - 2 * float(m1.q(V1)) * N * v2, ib2),
    }


def boundary(v2, crit, bridge, m1, m2):
    """Lowest power in [P_MIN, P_MAX] above which the bridge is soft up to P_MAX (None: soft everywhere)."""
    ps = np.linspace(P_MIN, P_MAX, 9901)
    soft = np.array([margins(phi_of_power(p, v2), v2, m1, m2)[crit][bridge - 1] > 0 for p in ps])
    if soft.all():
        return None
    k = int(np.where(~soft)[0].max())
    if k == len(ps) - 1:
        return float("inf")
    f = lambda p: margins(phi_of_power(p, v2), v2, m1, m2)[crit][bridge - 1]
    return float(brentq(f, ps[k], ps[k + 1]))


def e_leg(m, v, vr):
    vr = min(max(vr, 0.0), v)
    return float(m.e(vr) + v * (m.q(v) - m.q(v - vr)) - (m.e(v) - m.e(v - vr)))


def main():
    sc, origin = devices.load_scalars()
    m1, m2 = devices.fit(sc["primary"])[0], devices.fit(sc["secondary"])[0]
    out = {"what": "Checker's closed-form values; evidence type: analysis", "device_scalars_origin": origin,
           "parameters": {"V1": V1, "n": N, "L": L, "Lm": LM, "f": F},
           "note": "Eoss and Qoss at 800 V (bridge 1) and 400 V (bridge 2) are the database scalars; at other "
                   "port-2 voltages they come from the checker's capacitance law (ratio 8)."}
    out["boundaries_W"] = {
        f"{v2:g}V": {c: {f"bridge{b}": boundary(v2, c, b, m1, m2) for b in (1, 2)} for c in ("A", "B1", "B2")}
        for v2 in (350.0, 375.0, 400.0, 425.0, 450.0)}
    out["minimum_currents_A"] = {
        "B1_bridge1": math.sqrt(8 * float(m1.e(V1)) / L), "B1_bridge2_at_400V": math.sqrt(8 * float(m2.e(400.0)) / L),
        "B2_bridge1_at_400V": math.sqrt(4 * float(m1.q(V1)) * N * 400.0 / L),
        "magnetising_peak_at_400V": math.pi * N * 400.0 / (2 * W * LM)}
    # plane fraction, uniform in power and voltage
    ps, vs = np.linspace(P_MIN, P_MAX, 397), np.linspace(350.0, 450.0, 201)
    count = {c: 0 for c in ("A", "B1", "B2")}
    for v2 in vs:
        for p in ps:
            mg = margins(phi_of_power(p, v2), v2, m1, m2)
            for c in count:
                count[c] += mg[c][0] > 0 and mg[c][1] > 0
    out["plane_fraction_all_eight_soft_pct"] = {c: 100.0 * k / (len(ps) * len(vs)) for c, k in count.items()}
    out["plane_grid"] = {"power_points": len(ps), "voltage_points": len(vs)}
    # the same on the node grid the pre-registered plane was evaluated on by the builder (100 W and 5 V steps,
    # every node weighted equally), to separate a difference of quadrature from a difference of criterion
    ps, vs = np.arange(100.0, 10001.0, 100.0), np.arange(350.0, 451.0, 5.0)
    count = {c: 0 for c in ("A", "B1", "B2")}
    for v2 in vs:
        for p in ps:
            mg = margins(phi_of_power(p, v2), v2, m1, m2)
            for c in count:
                count[c] += mg[c][0] > 0 and mg[c][1] > 0
    out["plane_fraction_on_100W_5V_node_grid_pct"] = {c: 100.0 * k / (len(ps) * len(vs)) for c, k in count.items()}
    # turn-on loss from the charge and energy balance
    loss = {"fully_hard_bridge1_W": 4 * F * e_leg(m1, V1, V1),
            "fully_hard_bridge1_as_4fQV_W": 4 * F * float(m1.q(V1)) * V1,
            "fully_hard_bridge2_at_350V_W": 4 * F * e_leg(m2, 350.0, 350.0),
            "fully_hard_bridge2_at_400V_W": 4 * F * e_leg(m2, 400.0, 400.0)}
    for vr in (635.0, 690.0, 757.0, 656.4):
        loss[f"bridge1_at_{vr:g}V_W"] = 4 * F * e_leg(m1, V1, vr)
    out["turn_on_loss"] = loss
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
