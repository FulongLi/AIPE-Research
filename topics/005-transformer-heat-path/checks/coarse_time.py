"""Method checks: the two open anchors, and the time of one coarse evaluation. Usage: coarse_time.py"""
import sys
import time
from pathlib import Path

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl
from skfem import Basis, ElementTriP2, MeshTri

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from anchors import MU0, at, harmonic, lines, load, mass, stiff  # noqa: E402


def bar_axial(W, t, sigma, f, H, n):
    """Loss per length of a bar in an axial field H (peak): horizontal section, field as unknown."""
    d = (np.pi * f * MU0 * sigma) ** -.5
    g = lambda a, m: a / 2 * np.tanh(2.2 * np.linspace(-1, 1, m + 1)) / np.tanh(2.2)
    m = MeshTri.init_tensor(g(W, 10 * n), g(t, 3 * n))
    b = Basis(m, ElementTriP2())
    K = stiff.assemble(b, c=1 / sigma); M = mass.assemble(b, c=1.0)
    x = np.zeros(b.N, complex); D = b.get_dofs().all(); x[D] = H
    A = (K + 2j * np.pi * f * MU0 * M).tocsr(); I = b.complement_dofs(D)
    x[I] = spl.spsolve(A[I][:, I].tocsc(), -(A @ x)[I])
    return .5 * float(np.real(np.conj(x) @ (K @ x)))


def bar_series(W, t, sigma, f, H, N=2001):
    """Closed form: double sine series. P = 1/2 Re(H* E-flux) from the mean field in the bar."""
    k2 = 2j * np.pi * f * MU0 * sigma
    m = np.arange(1, N, 2)
    a = (m * np.pi / W) ** 2; b = (m[:, None] * np.pi / t) ** 2
    mean = 1 - (64 / np.pi ** 4 * k2 / (a + b + k2) / (m ** 2 * m[:, None] ** 2)).sum()
    return .5 * 2 * np.pi * f * MU0 * W * t * H ** 2 * float(-np.imag(mean))


def box_fv(L, k, q, n):
    """Finite volumes: heated box, faces at zero, anisotropic. Returns the centre-region peak."""
    ops = []
    for i in range(3):
        h = L[i] / n
        T = sp.diags([-np.ones(n - 1), np.full(n, 2.), -np.ones(n - 1)], [-1, 0, 1]).tolil(); T[0, 0] = T[-1, -1] = 3
        ops.append(T.tocsr() * (k[i] / h ** 2))
    I = sp.identity(n)
    A = sp.kron(sp.kron(ops[0], I), I) + sp.kron(sp.kron(I, ops[1]), I) + sp.kron(sp.kron(I, I), ops[2])
    A = A.tocsr(); x, info = spl.cg(A, np.full(n ** 3, q), M=sp.diags(1 / A.diagonal()), rtol=1e-9)
    assert info == 0
    return float(x.max())


def box_series(L, k, q, N=121):
    m = np.arange(1, N, 2); s = (-1.) ** ((m - 1) // 2)
    a, b, c = np.meshgrid(m, m, m, indexing="ij"); sg = s[:, None, None] * s[None, :, None] * s[None, None, :]
    lam = np.pi ** 2 * (k[0] * (a / L[0]) ** 2 + k[1] * (b / L[1]) ** 2 + k[2] * (c / L[2]) ** 2)
    return float((q * 64 / np.pi ** 3 * sg / (a * b * c * lam)).sum())


def window(t_sheet, d, f, n=3):
    """Vertical window section: three winding blocks, a sheet in each P/S gap position given by d."""
    s = 4.4e7; wind = [(.0016, .00421, 1), (.00441, .00814, -2), (.00834, .01095, 1)]
    xs = [(0, d[0], 4)]
    for i, a in enumerate(d):
        nxt = d[i + 1] if i + 1 < len(d) else .013
        xs += [(a, a + t_sheet, 2 * n), (a + t_sheet, nxt, 8)]
    ex = [np.array([a, b]) for a, b, _ in wind]
    ax = np.unique(np.concatenate([lines(*xs)] + ex).round(9)); ax = ax[np.insert(np.diff(ax) > 2e-6, 0, True)]
    m = MeshTri.init_tensor(ax, lines((0, .016, 8), (.016, .019, 10), (.019, .0202, 4), (.0202, .0219, 3)))
    b = Basis(m, ElementTriP2()); om = 2 * np.pi * f
    K = stiff.assemble(b, c=1 / MU0).astype(complex)
    J = at(b, lambda x, y: sum(sg * 180.7 / (.0404 * (hi - lo)) * ((x > lo) & (x < hi) & (y < .0202)) for lo, hi, sg in wind))
    rhs = load.assemble(b, c=J).astype(complex); blk, ar, mk = [], [], []
    for a in d:
        c = at(b, lambda x, y: s * ((x > a) & (x < a + t_sheet) & (y < .019)))
        K = K + 1j * om * mass.assemble(b, c=c); blk.append(load.assemble(b, c=c)); ar.append((c * b.dx).sum()); mk.append(c)
    C = sp.csr_matrix(np.array(blk).T); A = sp.bmat([[K, -C], [-1j * om * C.T, sp.diags(ar)]], format="csr")
    r = np.concatenate([rhs, np.zeros(len(d))]); keep = np.arange(1, len(r)); x = np.zeros(len(r), complex)
    x[keep] = spl.spsolve(A[keep][:, keep].tocsc(), r[keep]); u = np.asarray(b.interpolate(x[:b.N]))
    return [float((c * np.abs(x[b.N + i] - 1j * om * u) ** 2 * b.dx).sum()) for i, c in enumerate(mk)], b.N  # W/m, both halves


if __name__ == "__main__":
    for W, t in ((4e-3, 4e-4), (10e-3, 8e-4)):
        c = bar_series(W, t, 4.4e7, 1e5, 4473.); v = [bar_axial(W, t, 4.4e7, 1e5, 4473., n) for n in (4, 8)]
        print(f"bar {W * 1e3:.0f} x {t * 1e3:.1f} mm in axial field, W/m: series {c:.4f} FE {v[1]:.4f} error {v[1] / c - 1:+.2%} halving {v[1] / v[0] - 1:+.2%}")
    L, k = (4e-3, 40e-3, 60e-3), (.47, .47, 154.)
    c = box_series(L, k, 3e5); v = [box_fv(L, k, 3e5, n) for n in (21, 41)]
    print(f"heated anisotropic box, K: series {c:.4f} FV {v[1]:.4f} error {v[1] / c - 1:+.2%} halving {v[1] / v[0] - 1:+.2%}")
    t0 = time.time()
    for h in (1, 3, 5, 7):
        loss, N = window(4e-4, [4.0e-3, 8.0e-3], h * 1e5)
        if h == 1: print("window section, sheets in the P/S gaps, W/m:", np.round(loss, 1), "closed form", 1116.1 * .038)
    print(f"field, one section, four harmonics, {N} unknowns: {time.time() - t0:.2f} s")
    loss, _ = window(5e-4, [5e-4], 1e5); print("window section, sheet at the inner null, W/m:", np.round(loss, 4))
    t0 = time.time(); box_fv(L, k, 3e5, 37); print(f"heat, 37^3 = {37 ** 3} cells: {time.time() - t0:.2f} s")
