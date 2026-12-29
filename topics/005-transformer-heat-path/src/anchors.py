"""Closed-form anchors for topic 005. Writes results/anchors.json; under a minute.
Harmonic field: A_z formulation with a current constraint per conductor (P2 triangles).
Heat: conduction with a surface coefficient (P2). Each case on a mesh and on its refinement."""
import json
from pathlib import Path

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl
from skfem import (Basis, BilinearForm, ElementTriP2, FacetBasis, LinearForm, MeshTri)
from skfem.helpers import dot, grad

MU0 = 4e-7 * np.pi


@BilinearForm
def stiff(u, v, w):
    return w.c * dot(grad(u), grad(v))


@BilinearForm
def mass(u, v, w):
    return w.c * u * v


@LinearForm
def load(v, w):
    return w.c * v


def at(basis, fun):
    """Material value by element centre."""
    c = basis.mesh.p[:, basis.mesh.t].mean(axis=1)
    return np.broadcast_to(fun(*c)[:, None], basis.dx.shape)


def harmonic(mesh, regions, sigma, freq, currents, dirichlet=None, neumann=None):
    """Loss per unit length, W/m (peak phasors), per region. regions: functions (x, y) -> bool."""
    b = Basis(mesh, ElementTriP2())
    om = 2 * np.pi * freq
    K = stiff.assemble(b, c=at(b, lambda x, y: np.full_like(x, 1 / MU0))).astype(complex)
    rhs = np.zeros(b.N, complex)
    blocks, areas = [], []
    for r in regions:
        s = at(b, lambda x, y: sigma * r(x, y))
        K = K + 1j * om * mass.assemble(b, c=s)
        blocks.append(load.assemble(b, c=s))
        areas.append(float((s * b.dx).sum()))
    for where, h in (neumann or []):
        fb = FacetBasis(mesh, ElementTriP2(), facets=mesh.facets_satisfying(where, boundaries_only=True))
        rhs += h * load.assemble(fb, c=1.0)
    # unknowns A and the voltage gradient g of each region: J = sigma (g - j w A), integral J = I
    n = len(regions)
    C = sp.csr_matrix(np.array(blocks).T)
    M = sp.bmat([[K, -C], [-1j * om * C.T, sp.diags(areas)]], format="csr")
    f = np.concatenate([rhs, np.array(currents, complex)])
    x = np.zeros(b.N + n, complex)
    if dirichlet:
        where, val = dirichlet
        D = b.get_dofs(where).all()
        x[D] = val(*b.doflocs[:, D])
    else:
        D = np.array([0])
    I = np.setdiff1d(np.arange(b.N + n), D)
    x[I] = spl.spsolve(M[I][:, I].tocsc(), (f - M @ x)[I])
    A = b.interpolate(x[:b.N])
    out = []
    for i, r in enumerate(regions):
        J = sigma * at(b, r) * (x[b.N + i] - 1j * om * np.asarray(A))
        out.append(float((np.abs(J) ** 2 * b.dx).sum() / (2 * sigma)))
    return out


def lines(*parts):
    return np.unique(np.concatenate([np.linspace(a, c, n + 1) for a, c, n in parts]).round(9))


def heat(mesh, k, q, h_where, h):
    """Peak temperature above ambient."""
    b = Basis(mesh, ElementTriP2())
    fb = FacetBasis(mesh, ElementTriP2(), facets=mesh.facets_satisfying(h_where, boundaries_only=True))
    K = stiff.assemble(b, c=at(b, k)) + mass.assemble(fb, c=float(h))
    return float(spl.spsolve(K.tocsc(), load.assemble(b, c=at(b, q))).max())


def main():
    s, f = 4.4e7, 1e5
    d = (np.pi * f * MU0 * s) ** -.5
    G = lambda x: (np.sinh(x) - np.sin(x)) / (np.cosh(x) + np.cos(x))
    res = {}

    def record(name, closed, values, tol):
        err, mesh_change = values[-1] / closed - 1, values[-1] / values[-2] - 1
        res[name] = {"closed_form": closed, "coarse": values[-2], "fine": values[-1], "error": err,
                     "change_on_halving": mesh_change, "tolerance": tol,
                     "passed": bool(abs(err) < tol and abs(mesh_change) < tol)}

    H, w, t = 4473., 1e-3, 4e-4
    vals = []
    for n in (6, 12):
        m = MeshTri.init_tensor(lines((-2 * t, -t / 2, n), (-t / 2, t / 2, 2 * n), (t / 2, 2 * t, n)), lines((0, w, 4)))
        vals.append(harmonic(m, [lambda x, y: abs(x) < t / 2], s, f, [0.],
                             neumann=[(lambda x: x[0] < -2 * t + 1e-9, H), (lambda x: x[0] > 2 * t - 1e-9, -H)])[0] / w)
    record("plate in parallel field, 0.4 mm copper, W/m2", H ** 2 / (s * d) * G(t / d), vals, .02)

    # three foils in series, field zero left of the first one: Dowell, exact for this 1-D case
    t, g, N, cur = 2e-4, 1e-4, 3, 1.0
    vals = []
    for n in (4, 8):
        parts = [(-g, 0, 2)]
        for i in range(N):
            parts += [(i * (t + g), i * (t + g) + t, 2 * n), (i * (t + g) + t, (i + 1) * (t + g), 2)]
        m = MeshTri.init_tensor(lines(*parts), lines((0, w, 4)))
        reg = [lambda x, y, a=i * (t + g): (x > a) & (x < a + t) for i in range(N)]
        end = N * (t + g)
        vals.append(sum(harmonic(m, reg, s, f, [cur] * N, neumann=[(lambda x: x[0] > end - 1e-9, -N * cur / w)])))
    x = t / d
    record("Dowell, three 0.2 mm foils, resistance factor", x * ((np.sinh(2 * x) + np.sin(2 * x)) / (np.cosh(2 * x) - np.cos(2 * x))
                              + 2 / 3 * (N ** 2 - 1) * G(x)),
           [v / (N * cur ** 2 / (2 * s * w * t)) for v in vals], .02)

    # thin strip in a transverse field, resistance-limited (1 kHz): sigma w^2 B^2 W^3 t / 24 per length, peak B
    W, t2, f2, B, R = 2e-3, 1e-4, 1e3, 1e-3, 2e-2
    vals = []
    for n in (8, 16):
        ax = lines((-R, -W / 2, 3 * n), (-W / 2, W / 2, 4 * n), (W / 2, R, 3 * n))
        ay = lines((-R, -t2 / 2, 3 * n), (-t2 / 2, t2 / 2, n // 4), (t2 / 2, R, 3 * n))
        m = MeshTri.init_tensor(ax, ay)
        vals.append(harmonic(m, [lambda x, y: (abs(x) < W / 2) & (abs(y) < t2 / 2)], s, f2, [0.],
                             dirichlet=(lambda x: np.maximum(abs(x[0]), abs(x[1])) > R - 1e-9, lambda x, y: -B * x))[0])
    record("strip in transverse field at 1 kHz, W/m", s * (2 * np.pi * f2 * B) ** 2 * W ** 3 * t2 / 24, vals, .02)

    # heated slab behind a second layer, surface coefficient outside
    q, k1, k2, l1, l2, h = 2e5, .8, .3, 5e-3, 1.3e-3, 47.
    vals = []
    for n in (4, 8):
        m = MeshTri.init_tensor(lines((0, l1, 2 * n), (l1, l1 + l2, n)), lines((0, 1e-3, 2)))
        vals.append(heat(m, lambda x, y: np.where(x < l1, k1, k2), lambda x, y: q * (x < l1),
                         lambda x: x[0] > l1 + l2 - 1e-9, h))
    record("heated slab, layer and surface coefficient, K", q * l1 ** 2 / (2 * k1) + q * l1 * (l2 / k2 + 1 / h), vals, .001)

    p = Path(__file__).resolve().parents[1] / "results" / "anchors.json"
    p.write_text(json.dumps(res, indent=1) + "\n")
    for k, v in res.items():
        print(f"{k:55s} closed {v['closed_form']:.5g} FE {v['fine']:.5g} error {v['error']:+.2%} "
              f"halving {v['change_on_halving']:+.2%} {'ok' if v['passed'] else 'FAILED'}")


if __name__ == "__main__":
    main()
