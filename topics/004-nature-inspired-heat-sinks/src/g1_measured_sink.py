"""Gate G1: plate-fin sink RF-7 of arXiv 2612.24937, which its authors cast and measured in a wind tunnel.
Geometry, air and metal properties and inlet turbulence from the text of that paper. Half sink (symmetry).
Usage: g1_measured_sink.py <work dir> <mesh factor, 1 = finest> <sst|laminar> <iterations> <output json>
"""
import json, sys
import numpy as np
from boxcase import *

work, fac, model, iters, outp = sys.argv[1], float(sys.argv[2]), sys.argv[3], int(sys.argv[4]), sys.argv[5]
mm = 1e-3
air = dict(rho=1.204, mu=1.8e-5, cp=1005., pr=0.71)
U, Tin, Q, KM = 3.7, 294.65, 25., 130.
N, Hf, Lf = 7, 38., 36.
t = 0.30 * 40 ** 3 / (N * Hf * Lf); p = (40 - 4 - t) / (N - 1)
w = .05 * fac  # first cell at a wall, mm
big = .45 * fac
parts = [np.linspace(0, t / 2, max(2, round(2 / fac)) + 1)]
for i in range(1, 4):
    a, b = i * p - t / 2, i * p + t / 2
    parts += [spaced((i - 1) * p + t / 2, a, w, w, big), np.linspace(a, b, max(2, round(4 / fac)) + 1)]
parts.append(spaced(3 * p + t / 2, 25., w, w, 1.2 * fac))
y = join(*parts)
z = join(np.linspace(-3, 0, max(2, round(4 / fac)) + 1), spaced(0, Hf, w, w, 2.0 * fac), spaced(Hf, 40., w, w, .4 * fac))
x = join(spaced(0, 85, None, 1.2 * fac, 8 * fac), spaced(85, 92, 1.2 * fac, .15 * fac, 1.2 * fac),
         spaced(92, 128, .15 * fac, .15 * fac, 2.0 * fac), spaced(128, 135, .15 * fac, 1.2 * fac, 1.2 * fac), spaced(135, 300, 1.2 * fac, None, 10 * fac))
c = lambda v: (v[1:] + v[:-1]) / 2
X, Y, Z = np.meshgrid(c(x), c(y), c(z), indexing="ij")
cell = np.where(Z > 0, 1, 0)
base = (Z < 0) & (X > 85) & (X < 135)
fin = (Z > 0) & (Z < Hf) & (X > 92) & (X < 128) & (np.abs(Y - np.round(Y / p) * p) < t / 2) & (Y < 3 * p + t / 2)
cell[base | fin] = 2


def outer(ax, side, nb):
    if nb == 0:
        return "walls"
    return {(0, 0): "inlet", (0, 1): "outlet", (1, 0): "symmetry", (1, 1): "walls", (2, 0): "heated", (2, 1): "walls"}[(ax, side)]


k = 1.5 * (.02 * U) ** 2
om = k ** .5 / (.09 ** .25 * 3.11e-3)
info = write_case(work, x * mm, y * mm, z * mm, cell, outer, U, Tin, air, KM, Q / (.05 * .05), (k, om) if model == "sst" else None, iters)
print(info, len(x), len(y), len(z), flush=True)
rc, sec = run(work)
h = history(work)
last = h[h[:, 0] > h[-1, 0] - 500]
R = (h[:, 1] - Tin) / Q
res = {"model": model, "mesh_factor": fac, **info, "iterations": int(h[-1, 0]), "return_code": rc, "seconds": sec, "R_K_per_W": R[-1], "dp_Pa": h[-1, 2],
       "change_last_500_percent": [100 * np.ptp(last[:, 1]) / (h[-1, 1] - Tin), 100 * np.ptp(last[:, 2]) / h[-1, 2]],
       "energy_balance": air["rho"] * U * .05 * .04 * air["cp"] * (h[-1, 3] - Tin) / Q - 1,
       "source_simulated_R": 1.043, "source_measured_R": 1.043 * 1.08, "source_simulated_dp_Pa": 11.2}
json.dump(res, open(outp, "w"), indent=1, default=float)
print(res)
