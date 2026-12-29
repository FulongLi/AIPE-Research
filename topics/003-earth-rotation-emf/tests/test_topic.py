"""Fast checks: python -m pytest tests (about 20 s)."""
import sys
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import q2_mill as mill
from anchor_eq25 import P, eq25
from q2_refit import fit
from route_a import NOM, Section


def test_anchor():
    assert abs(eq25(P) * 1e6 + 13.7) < 0.2


def test_route_a_sees_a_generator_and_not_the_device():
    assert abs(Section(vm=1, vg=1).run(60e-6, 200)[2][-1]["voltage_shell_lead_V"]) < 1e-9
    v = Section(vm=1, vg=0, sigma=NOM["sigma"] / 1000).report(0, *Section(vm=1, vg=0, sigma=NOM["sigma"] / 1000).steady())
    assert abs(v["voltage_shell_lead_V"] / -8.596520e-3 - 1) < 1e-6


def test_modes_against_finite_differences():
    """Rod with side exchange, linear air profile, scan plus ramp: end-to-end difference after 3 h."""
    n, k, C, h = 400, 4.0, 3.6e6, 8.0
    A = np.pi * 1e-4 * (1 - .61 ** 2)
    lam, al = h * 2 * np.pi * .01 / (C * A) * 3600, k / C * 3600
    z = (np.arange(n) + .5) / n * mill.L - mill.L / 2
    dz, a0, da, q, ramp = z[1] - z[0], .1, .2, 1 / 1.5, .03

    def steady():
        M = np.diag(np.full(n, -lam - 2 * al / dz ** 2)) + np.diag(np.full(n - 1, al / dz ** 2), 1) + np.diag(np.full(n - 1, al / dz ** 2), -1)
        M[0, 0] += al / dz ** 2; M[-1, -1] += al / dz ** 2
        return M
    M = steady()
    air = lambda t: (a0 + da * (1 - np.exp(-q * t)) + ramp * t) * z / mill.L
    s = solve_ivp(lambda t, T: M @ T + lam * air(t), (0, 3), np.linalg.solve(M, -lam * air(0)), method="BDF", rtol=1e-8, atol=1e-10, jac=M)
    fd = np.interp(mill.LC / 2, z, s.y[:, -1]) * 2
    m = np.arange(12) * 2 + 1.0
    mu = al * (m * np.pi / mill.L) ** 2
    f = 8 / (m * np.pi) ** 2 * (-1) ** np.arange(12) * np.sin(m * np.pi * mill.LC / (2 * mill.L))
    exact = (mill.response(lam + mu, lam / (lam + mu), q, a0, da, ramp, 3.0) * f).sum()
    assert abs(fd - exact) < 2e-4


def test_mill_fit_recovers_an_injected_offset():
    rng = np.random.default_rng(0)
    x = rng.uniform(-.15, .15, (3, 4, 45))
    off = np.array([-17.3, 0, 17.3, 0]) / 417
    s, o, ok = mill.fit(x, x + off[:, None], np.ones_like(x, bool))
    assert ok.all() and np.allclose(o, off) and np.allclose(s, 1)


def test_no_coupling_gives_no_offset():
    n, rng = 500, np.random.default_rng(1)
    d = {k: rng.uniform(v[0], v[1], n) for k, v in mill.RANGES.items()}
    s, o, sp, ok = mill.thermal(d, (), True, [np.zeros(n)] * 3, 12, rng, n)
    assert np.abs(o).max() < 1e-9 and np.allclose(s, 1)


def test_refit_recovers_a_line():
    x = np.linspace(-.1, .1, 20)
    g = [np.stack([x, 400 * x + a, np.full(20, 2.0)], -1) for a in (-17, 0, 17)]
    s, o, _ = fit(g)
    assert abs(s - 400) < 1e-3 and np.allclose(o, [-17, 0, 17], atol=1e-3)


def test_spot_symmetry():
    """An even profile reverses at 180 deg, an odd one does not; a uniform coefficient gives nothing."""
    one = lambda v: np.array([v])
    d = {"spot_K": one(.3), "spot_width_m": one(.05), "surface_W": one(8.0), "conductivity": one(4.0)}
    f = lambda c, e, o: mill.spot_offset(d, one(c), one(e), one(o), True)[0]
    assert abs(f(.07, .1, 0) + f(-.07, .1, 0)) < 1e-9 and abs(f(.07, .1, 0)) > .1
    assert abs(f(.07, 0, .1) - f(-.07, 0, .1)) < 1e-9
    assert f(.07, 0, 0) == 0
