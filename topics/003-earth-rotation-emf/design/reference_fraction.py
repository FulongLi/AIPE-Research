"""Planning check for the Q2 rule: fraction of draws that meet the published conditions for a
reference mechanism with exactly the published symmetry and only its size unknown."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from anchor_eq25 import P, U, betas, eq25  # noqa: E402

rng = np.random.default_rng(3)
n = 400_000
slopes = abs(rng.normal(0, .05, n) - rng.normal(0, .05, n)) <= 0.03     # two pieces, 5 % spread each
hit = lambda odd: abs(odd - 17.3) <= 3.0
ref = np.mean(hit(rng.uniform(-100, 100, n)) & slopes)
mu, sg = rng.normal(P["mu_r"], U["mu_r"], n).clip(500), rng.normal(P["sigma"], U["sigma"], n).clip(.1)
claim = np.mean(hit(-1e6 * eq25({**P, "mu_r": mu, "sigma": sg})) & slopes)
print(f"slope condition alone {slopes.mean():.3f}; f0 {ref:.4f}; eq. (25) {claim:.4f}, ratio {claim/ref:.1f}")
b1 = betas(P)[0]
m, r2 = P["mu_r"], P["ratio"]**2
b3 = P["B"] * (1 - r2) * (m*m - 1) / ((m + 1)**2 - r2 * (m - 1)**2)
lead = P["B"] + b3 * (0.010 / 0.020)**2
print(f"v_g = 0 control: wall {b1*1e6:.2f} uT, lead at x = -20 mm {lead*1e6:.2f} uT, "
      f"voltage {P['v']*P['l']*(b1-lead)*1e3:.4f} mV")
