"""Planning check: litz loss for spread and packed turns, and what harmonics add to the plate loss.
Usage: harmonics.py <magnetics-design-result.json of AIPE-Workflows df09ed6>"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estimate import MU0, plate_loss  # noqa: E402

e = json.load(open(sys.argv[1]))["data"]["excitation"]
H = {w: [(x["n"], x["amplitude"]) for x in e[f"{w}_current"]["harmonics"] if x["n"] % 2] for w in ("primary", "secondary")}
rho = 2.27e-8


def prox(w, h, strands, length, at):
    """Strands of 0.1 mm in a transverse field rising linearly over the build, W."""
    return sum(np.pi * (2 * np.pi * n * 1e5 * MU0 * at * a / h) ** 2 / 3 * 1e-16 / (128 * rho) * strands * length for n, a in H[w])


for name, hp, hs in (("spread, 40.4 mm", .0404, .0404), ("packed, 26.1 and 37.3 mm", .0261, .0373)):
    print(f"litz proximity loss, {name}: primary {prox('primary', hp, 436, 2.948, 10):.2f} W, secondary {prox('secondary', hs, 889, 1.474, 5):.2f} W")
print("AIPE tool: 5.74 and 2.98 W (used), 2.32 and 2.45 W (its reference value)")
area = .0404 * (.137 + .158)
for t in (1e-4, 2e-4, 4e-4, 8e-4, 1e-3):
    p = [plate_loss(10 * a / .0404, t, 4.4e7, n * 1e5) * area for n, a in H["primary"]]
    print(f"copper {t * 1e3:.1f} mm in both P/S gaps: fundamental {p[0]:.2f} W, up to 7th {sum(p[:4]):.2f} W, up to {H['primary'][len(p) - 1][0]}th {sum(p):.2f} W")
