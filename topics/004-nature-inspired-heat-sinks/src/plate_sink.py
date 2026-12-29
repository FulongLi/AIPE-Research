"""Plate-fin sink of the study: strip and full-width conjugate cases, and strip + whole-sink conduction.

Effective geometry: each wall grown by the lost gap; the fin conductivity is reduced so that thickness times
conductivity is that of the drawn fin. Constant air properties at 325 K, laminar.
"""
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve
from boxcase import *

mm = 1e-3
AIR = dict(rho=1.086, mu=1.961e-5, cp=1007., pr=0.703)
KAIR = AIR["mu"] * AIR["cp"] / AIR["pr"]
TIN, P, W, L, HT = 313.15, 4 * 17.446227058701883, 100., 100., 46.
FOOT = [(25., 25.), (75., 25.)]; FX, FY = 20., 16.  # centres in the half sink and size, mm
on_foot = lambda x, y: np.any([(abs(x / mm - a) < FX / 2) & (abs(y / mm - b) < FY / 2) for a, b in FOOT], axis=0)


class Plate:
    def __init__(self, t, b, tb, loss=0.30, k=168.):
        """Drawn fin thickness, drawn gap (minimum), base thickness, lost gap per wall, all mm."""
        self.te, self.tb, self.k, self.kf = t + 2 * loss, tb, k, k * t / (t + 2 * loss)
        n = int((W - self.te) // (t + b)) + 1
        self.n = n - n % 2  # even: the symmetry plane lies in a gap
        self.pitch = (W - self.te) / (self.n - 1); self.gap = self.pitch - self.te
        self.H = HT - tb
        self.mass = 2700 * (W * L * tb + self.n * t * self.H * L) * 1e-9


def grids(s, fac, full):
    g = lambda a, b: spaced(a, b, .10 * fac, .10 * fac, .22 * fac, 1.25)
    nf = max(1, round(2 / fac))
    if full:
        parts, y0 = [spaced(0, s.gap / 2, None, .10 * fac, .22 * fac, 1.25)], s.gap / 2
        for i in range(s.n // 2):
            parts.append(np.linspace(y0, y0 + s.te, 2 * nf + 1)); y0 += s.te
            if i < s.n // 2 - 1:
                parts.append(g(y0, y0 + s.gap)); y0 += s.gap
        y = join(*parts)
    else:
        y = join(spaced(0, s.gap / 2, None, .10 * fac, .22 * fac, 1.25), np.linspace(s.gap / 2, s.pitch / 2, nf + 1))
    z = join(np.linspace(-s.tb, 0, max(3, round(5 / fac)) + 1), spaced(0, s.H, .12 * fac, .12 * fac, 2.0 * fac))
    x = join(spaced(-20, 0, None, .12 * fac, 3 * fac), spaced(0, L, .12 * fac, .25 * fac, 2.2 * fac), spaced(L, L + 50, .25 * fac, None, 5 * fac))
    return x, y, z


def snap(v, marks):
    """Move the nearest grid node onto each mark (device outlines), so that exactly the real footprints are heated."""
    v = v.copy()
    for m in marks:
        v[np.abs(v - m).argmin()] = m
    assert (np.diff(v) > 0).all()
    return v


def build(case, s, fac, U, full, k_metal, iters, procs=4, aligned=False):
    x, y, z = grids(s, fac, full)
    if aligned:
        x = snap(x, [a + e * FX / 2 for a, b in FOOT for e in (-1, 1)])
        y = snap(y, [17.])  # the outer edge, 33 mm, lies 0.03 mm from a fin side, which is left where it is
    c = lambda v: (v[1:] + v[:-1]) / 2
    X, Y, Z = np.meshgrid(c(x), c(y), c(z), indexing="ij")
    inx = (X > 0) & (X < L)
    fin = ((Y - s.gap / 2) % s.pitch < s.te) & (Y > s.gap / 2)
    cell = np.where(Z > 0, 1, 0); cell[inx & (Z < 0)] = 2; cell[inx & (Z > 0) & fin] = 2

    def outer(ax, side, nb):
        if nb == 0:
            return "walls"
        if (ax, side) == (2, 0):
            return ("heated", "cold", on_foot) if full else "heated"
        return {(0, 0): "inlet", (0, 1): "outlet", (1, 0): "symmetry", (1, 1): "walls" if full else "symmetry2", (2, 1): "walls"}[(ax, side)]
    if full:
        # the footprint area is that of the grid faces chosen, so that the total heat is exact
        A = (np.outer(np.diff(x), np.diff(y)) * on_foot(X[:, :, 0] * mm, Y[:, :, 0] * mm)).sum() * 1e-6
        q = P / 2 / A
    else:
        q = P / (W * L * 1e-6)
    os.makedirs(case, exist_ok=True)
    np.save(case + "/grid.npy", np.array([x, y, z], dtype=object), allow_pickle=True)
    return write_case(case, x * mm, y * mm, z * mm, cell, outer, U, TIN, AIR, k_metal, q, None, iters, procs)


def summary(case, s, U, full):
    h = history(case)
    hot = None
    if full:
        T, a, c = patch_values(case, int(h[-1, 0]), "metal", "T", "heated")
        w = [(abs(c[:, 0] / mm - f[0]) < FX / 2 + 1) for f in FOOT]
        hot = [float((T[m] * a[m]).sum() / a[m].sum() - TIN) / P for m in w]
    area = (W / 2 if full else s.pitch / 2) * s.H * 1e-6
    Q = U * W * s.H * 1e-6
    heat = P / 2 if full else P * (s.pitch / 2) / W
    tail = h[h[:, 0] >= h[-1, 0] - 500]
    return {"iterations": int(h[-1, 0]), "U_m_per_s": U, "flow_L_per_s": Q * 1e3, "dp_Pa": h[-1, 2], "air_power_W": Q * h[-1, 2],
            "R_mean_base": (h[-1, 1] - TIN) / P, "R_footprints": hot, "energy_error": AIR["rho"] * U * area * AIR["cp"] * (h[-1, 3] - TIN) / heat - 1,
            "change_last_500_percent": [100 * np.ptp(tail[:, 1]) / (h[-1, 1] - TIN), 100 * np.ptp(tail[:, 2]) / h[-1, 2]]}


def film(case, s, step):
    """h(x) in a strip: wall heat flux over (mean wall temperature - bulk air temperature), per slice of the grid."""
    g = np.load(case + "/geometry_air.npz")
    T, u = cell_values(case, step, "air", "T"), cell_values(case, step, "air", "U", 3)[:, 0]
    Tw, a, c = patch_values(case, step, "air", "T", "air_to_metal")
    k = list(g["names"]).index("air_to_metal"); own = g["owner"][g["start"][k] - g["first"]:][:g["size"][k]]
    i = g["cells"][own][:, 0]
    x, y, z = np.load(case + "/grid.npy", allow_pickle=True)
    cc = [(v[1:] + v[:-1]) / 2 for v in (x, y, z)]; cell = g["cells"]
    C = np.stack([cc[m][cell[:, m]] for m in range(3)], 1) * mm
    dist = np.abs(C[own] - c).max(1)  # box cells: only the normal component differs
    q = KAIR * (Tw - T[own]) / dist * a
    area = np.diff(y)[cell[:, 1]] * np.diff(z)[cell[:, 2]]
    nx = len(x) - 1; b = lambda ids, w: np.bincount(ids, w, nx)
    Tb = b(cell[:, 0], u * area * T) / b(cell[:, 0], u * area)
    # front and rear faces of the fin belong to slices outside the sink: move them to the first and last slice
    first, last = np.searchsorted(x, 0), np.searchsorted(x, L) - 1
    j = np.clip(i, first, last)
    qs, As, Ts = b(j, q), b(j, a), b(j, a * Tw)
    ok = slice(first, last + 1)
    return cc[0][ok], np.diff(x)[ok], As[ok] * qs[ok] / (Ts[ok] - As[ok] * Tb[ok]), Tb[ok], qs[ok].sum()  # h*A per slice, W/K


def whole_sink(s, xc, dx, hA, U, k_base, k_fin, footprint=True, rects=None, ny_gap=3, ny_fin=2, nzb=8, nzf=16):
    """3-D conduction in the half sink; each channel carries its own bulk air temperature along x; hA from the strip."""
    parts, y0 = [np.linspace(0, s.gap / 2, ny_gap + 1)], s.gap / 2
    for i in range(s.n // 2):
        parts.append(np.linspace(y0, y0 + s.te, 2 * ny_fin + 1)); y0 += s.te
        if i < s.n // 2 - 1:
            parts.append(np.linspace(y0, y0 + s.gap, 2 * ny_gap + 1)); y0 += s.gap
    y = join(*parts); yc = (y[1:] + y[:-1]) / 2; dy = np.diff(y)
    dz = np.r_[np.full(nzb, s.tb / nzb), np.full(nzf, s.H / nzf)]
    nx, ny, nz = len(xc), len(yc), nzb + nzf
    fin = ((yc - s.gap / 2) % s.pitch < s.te) & (yc > s.gap / 2)
    chan = np.where(fin, -1, np.floor((yc - s.gap / 2) / s.pitch + 1).astype(int)); nch = s.n // 2
    K = np.zeros((nx, ny, nz)); K[:, :, :nzb] = k_base; K[:, fin, nzb:] = k_fin
    ids = -np.ones(K.shape, int); ids[K > 0] = np.arange((K > 0).sum()); N = (K > 0).sum(); M = N + nx * nch
    d = [dx * mm, dy * mm, dz * mm]
    r, c, v = [], [], []

    def link(i, j, g):
        r.extend([i, j, i, j]); c.extend([i, j, j, i]); v.extend([g, g, -g, -g])
    for ax in range(3):
        lo = [slice(None)] * 3; hi = list(lo); lo[ax] = slice(0, -1); hi[ax] = slice(1, None)
        shp = [1] * 3; shp[ax] = -1; D = d[ax].reshape(shp)
        half = np.where(K > 0, D / 2 / np.where(K > 0, K, 1), np.inf)
        o = [m for m in range(3) if m != ax]
        s0, s1 = [1] * 3, [1] * 3; s0[o[0]] = -1; s1[o[1]] = -1
        A = np.broadcast_to(d[o[0]].reshape(s0) * d[o[1]].reshape(s1), K.shape)
        G = A[tuple(lo)] / (half[tuple(lo)] + half[tuple(hi)]); m = G > 0
        link(ids[tuple(lo)][m], ids[tuple(hi)][m], G[m])
    # wetted faces: fin sides and channel floor; the strip's hA belongs to half a fin side and half a floor
    per = s.H + s.gap / 2
    hx = hA / (per * mm * dx * mm)  # W/m2K on the plain wetted area
    air = lambda i, ch: N + i * nch + ch
    I = np.arange(nx)
    def wet(i, j, k, ch, area, depth, kk):
        link(ids[i, j, k], air(i, ch), 1 / (1 / (hx[i] * area) + depth / (kk * area)))
    for j in range(ny):
        if chan[j] >= 0:
            wet(I, np.full(nx, j), np.full(nx, nzb - 1), np.full(nx, chan[j]), d[0] * d[1][j], d[2][nzb - 1] / 2, k_base)
        else:
            for nb in (j - 1, j + 1):
                if 0 <= nb < ny and chan[nb] >= 0:
                    for k in range(nzb, nz):
                        wet(I, np.full(nx, j), np.full(nx, k), np.full(nx, chan[nb]), d[0] * d[2][k], d[1][j] / 2, k_fin)
    b = np.zeros(M)
    # air: the link rows hold heat taken up; add transport with upwind differences
    share = np.full(nch, s.gap); share[0] = s.gap / 2  # half channel at the symmetry plane
    mc = AIR["rho"] * AIR["cp"] * U * (W / 2) * s.H * 1e-6 * share / share.sum()
    for ch in range(nch):
        r.append(air(I, ch)); c.append(air(I, ch)); v.append(np.full(nx, mc[ch]))
        r.append(air(I[1:], ch)); c.append(air(I[1:] - 1, ch)); v.append(np.full(nx - 1, -mc[ch]))
    ex, ey = np.r_[xc - dx / 2, xc[-1] + dx[-1] / 2], y
    over = lambda e, lo, hi: np.clip(np.minimum(e[1:], hi) - np.maximum(e[:-1], lo), 0, None)
    if footprint:
        w = [np.outer(over(ex, f[0] - FX / 2, f[0] + FX / 2), over(ey, f[1] - FY / 2, f[1] + FY / 2)) for f in FOOT]
    else:
        w = [np.outer(dx, dy)]
    if rects is not None:
        w = [np.outer(over(ex, r0[0], r0[1]), over(ey, r0[2], r0[3])) for r0 in rects]
        q = sum(w) / sum(m.sum() for m in w) * P / 2  # equal flux on all heated area
    else:
        q = sum(m / m.sum() * P / 2 / len(w) for m in w)
    b[ids[:, :, 0].ravel()] += q.ravel()
    A = sp.coo_matrix((np.concatenate(v), (np.concatenate(r), np.concatenate(c))), shape=(M, M)).tocsc()
    T = spsolve(A, b, permc_spec="MMD_AT_PLUS_A")
    face = T[ids[:, :, 0]] + q / np.outer(d[0], d[1]) * d[2][0] / 2 / k_base
    return [float((m * face).sum() / m.sum() / P) for m in w]
