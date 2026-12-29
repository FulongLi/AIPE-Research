"""Sanity anchor: the published prediction, eq. (25) of doi 10.1103/PhysRevResearch.7.013285.

Reproduces the formula and its uncertainty, and checks the expansion against a direct
average of the closed-form field it was expanded from, eq. (18). It says nothing about
whether the formula is right. Writes results/anchor_eq25.json.
"""
import json
from pathlib import Path

import numpy as np
from scipy.special import kve

MU0 = 1.257e-6  # value printed in the paper
P = dict(mu_r=9500.0, sigma=2.07, b=0.010, ratio=0.61, B=45e-6, v=354.0, l=0.279)
U = dict(mu_r=2850.0, sigma=0.22)
SEED, DRAWS = 3, 200_000


def betas(p):
    d = (p["mu_r"] + 1) ** 2 - p["ratio"] ** 2 * (p["mu_r"] - 1) ** 2
    return tuple(2 * p["B"] * p["mu_r"] * (p["mu_r"] + s) / d for s in (1, -1))


def rm(p):
    return p["mu_r"] * MU0 * p["sigma"] * p["v"] * p["b"]


def eq25(p):
    r2, R = p["ratio"] ** 2, rm(p)
    bracket = np.log(R / 4) - r2 / (1 - r2) * np.log(p["ratio"]) + np.euler_gamma + 0.25
    return p["v"] * betas(p)[1] / 8 * p["l"] * R**2 * r2 * bracket


def eq18_average(p, nr, nphi):
    """l * v * (beta1 - <B_x>) with B_x from eq. (18), averaged over the wall."""
    b1, b2 = betas(p)
    a, b, k = p["ratio"] * p["b"], p["b"], rm(p) / (2 * p["b"])
    x, w = np.polynomial.legendre.leggauss(nr)
    rho = (0.5 * (b - a) * x + 0.5 * (b + a))[:, None]
    phi = 2 * np.pi * np.arange(nphi) / nphi
    kr, s = k * rho, np.sin(phi)
    k0, k1 = kve(0, kr) * np.exp(-kr), kve(1, kr) * np.exp(-kr)
    dev = b2 * (a / rho) ** 2 * np.exp(kr * s) * (
        (kr * np.cos(2 * phi) + kr**2 * s) * k1 - kr**2 * s**2 * k0)
    mean = np.sum(w[:, None] * rho * dev) / (np.sum(w[:, None] * rho) * nphi)
    return p["l"] * p["v"] * mean


def main():
    nominal = eq25(P)
    parts = {}
    for key, u in U.items():
        hi, lo = (eq25({**P, key: P[key] + s * u}) for s in (1, -1))
        parts[key] = abs(hi - lo) / 2
    rng = np.random.default_rng(SEED)
    draw = {k: rng.normal(P[k], U[k], DRAWS) for k in U}
    ok = (draw["mu_r"] > 1000) & (draw["sigma"] > 0)
    sample = eq25({**P, **{k: d[ok] for k, d in draw.items()}})
    uv = 1e6
    out = {
        "source": "doi 10.1103/PhysRevResearch.7.013285, eqs. (18), (19), (25), (26)",
        "inputs": P, "input_uncertainty": U,
        "magnetic_reynolds_number": rm(P),
        "published_uV": {"value": -13.7, "uncertainty": 7.2},
        "eq25_uV": nominal * uv,
        "eq25_linear_uncertainty_uV": float(np.hypot(*parts.values())) * uv,
        "eq25_percentiles_16_50_84_uV": (np.percentile(sample, [16, 50, 84]) * uv).tolist(),
        "draws_kept": int(ok.sum()),
        "eq18_direct_average_uV": {f"{n}x{4*n}": eq18_average(P, n, 4 * n) * uv for n in (8, 16, 32)},
        "eq25_at_datasheet_sigma_5_uV": eq25({**P, "sigma": 5.0}) * uv,
        "eq25_by_radius_ratio_uV": {str(r): eq25({**P, "ratio": r}) * uv for r in (0.61, 0.7, 0.8, 0.9)},
    }
    path = Path(__file__).resolve().parents[1] / "results" / "anchor_eq25.json"
    path.write_text(json.dumps(out, indent=2) + "\n")
    print(path.read_text())


if __name__ == "__main__":
    main()
