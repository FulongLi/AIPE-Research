"""Planning check: eq. (25) of doi 10.1103/PhysRevResearch.7.013285 for other axis directions.
Only the parts of v and B normal to the axis count, and only the part of B normal to v."""
import sys
from math import cos, radians, sin
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from anchor_eq25 import P, eq25  # noqa: E402

E_, N, U = np.eye(3)
v = E_
B = cos(radians(57.5)) * N - sin(radians(57.5)) * U


def emf(axis):
    axis = axis / np.linalg.norm(axis)
    vp = v - (v @ axis) * axis
    vn = np.linalg.norm(vp)
    drive = abs(np.cross(vp, B) @ axis) / vn
    return eq25({**P, "v": P["v"] * vn, "B": P["B"] * drive}) * 1e6, abs(np.cross(v, B) @ axis)


for name, plane in (("north-south", N), ("east-west", E_)):
    for t in (32.5, 0.0001, -32.5):
        a = cos(radians(t)) * plane + sin(radians(t)) * U
        if name == "east-west" and abs(t) < 1:
            continue
        e, lin = emf(a)
        print(f"{name:12s} inclined {t:6.1f} deg: eq. (25) {e:6.2f} uV; axial v x B, share {lin:.2f}")
