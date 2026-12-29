"""Added eddy loss of the metal parts: two vertical 2-D sections (window; end turns), end effect of the slit
from the closed form of a bar in an axial field. Real current phasors, odd harmonics 1 to 15."""
import json
from pathlib import Path

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl
from skfem import Basis, BilinearForm, ElementTriP2, FacetBasis, LinearForm, MeshTri
from skfem.helpers import dot, grad

from model import BUILD, HWIND, HX, HY, OL, ZW, ZY, layers

MU0 = 4e-7 * np.pi
CUR = json.load(open(Path(__file__).resolve().parents[1] / "data" / "currents.json"))
PH = {w: {n: a * np.exp(1j * p) for n, a, p in CUR[w]} for w in ("primary", "secondary")}
SOLVED, ALL = (1, 3, 7, 15), (1, 3, 5, 7, 9, 11, 13, 15)
S_CU = 5.8e7 / (1 + .00393 * 60)        # annealed copper at 80 degC, S/m


@BilinearForm
def _K(u, v, w): return w.c * dot(grad(u), grad(v))
@BilinearForm
def _M(u, v, w): return w.c * u * v
@LinearForm
def _L(v, w): return w.c * v


def graded(a, b, n):
    x = np.tanh(1.6 * np.linspace(-1, 1, n + 1)) / np.tanh(1.6)
    return (a + b) / 2 + (b - a) / 2 * x


def section(de, ph, end, f0=1e5, scale=1., cur=PH, solved=SOLVED):
    """{part: {n: loss in W/m, both halves}} for the parts m_in, m_out, m_g1, m_g2."""
    st, _ = layers(de, ph); d = 0.; xs, wind, parts = [], [], {}
    fl = de.flange if de.flange > 0 else 0.; e = {n: None for n, _ in st}
    for n, t in st:
        if n[0] == "w": wind.append((d, d + t)); k = 9 if de.flange > 0 and n != "w1" else 4
        elif n.startswith("m_"): k = 8
        else: k = 3 if t > 1e-3 else 1
        k = max(6 if n.startswith("m_") else 1, int(round(k / scale)))
        xs.append(graded(d, d + t, k) if n.startswith("m_") or (de.flange > 0 and n in ("w0", "w2")) else np.linspace(d, d + t, k + 1))
        if n.startswith("m_"):
            o = {"m_in": de.over_in, "m_out": de.over_out}.get(n, de.over_gap)
            parts[n] = [(d, d + t, 0., HWIND + max(o, fl if n in ("m_in", "m_out") else 0))]
        d += t
    if fl and "m_in" in parts: parts["m_in"].append((parts["m_in"][0][1], wind[0][0] + de.flange_len * BUILD[0], HWIND, HWIND + fl))
    if fl and "m_out" in parts: parts["m_out"].append((wind[2][1] - de.flange_len * BUILD[2], parts["m_out"][0][0], HWIND, HWIND + fl))
    if not parts: return {}
    lim = OL if not end else .05
    if d < lim - 1e-6: xs.append(d + (lim - d) * np.linspace(0, 1, 4 if not end else 11) ** (1. if not end else 1.6))
    flx = [v for r in parts.values() for q in r for v in q[:2]]
    x = np.unique(np.concatenate(xs + [np.array(flx)]).round(8))
    tops = sorted({round(q[3], 8) for r in parts.values() for q in r}); zz = [np.linspace(0, .014, max(2, int(4 / scale)) + 1), np.linspace(.014, .019, max(2, int(4 / scale)) + 1), np.linspace(.019, HWIND, max(2, int(4 / scale)) + 1)]
    if fl: zz += [graded(HWIND, HWIND + fl, max(6, int(8 / scale))), HWIND - np.array([.8e-3, .4e-3, .15e-3])]
    for t in tops: zz.append(np.array([t - 2e-4, t]))
    zz.append(np.linspace(HWIND, ZW, max(3, int(4 / scale)) + 1))
    if end: zz.append(ZW + (.05 - ZW) * np.linspace(0, 1, 9) ** 1.4); zz.append([ZY])
    z = np.unique(np.concatenate(zz).round(8)); z = z[np.insert(np.diff(z) > 2e-6, 0, True)]; x = x[np.insert(np.diff(x) > 2e-6, 0, True)]
    m = MeshTri.init_tensor(x, z); b = Basis(m, ElementTriP2()); c = m.p[:, m.t].mean(1)
    fld = lambda v: np.broadcast_to(np.asarray(v, float)[:, None], b.dx.shape)
    K = _K.assemble(b, c=1 / MU0); s = S_CU * (ph.s_print if de.metal == "print" else 1.)
    M = sp.csr_matrix(K.shape); blk, ar, mk = [], [], []
    for r in parts.values():
        ins = np.zeros(m.t.shape[1], bool)
        for a, bb, lo, hi in r: ins |= (c[0] > a) & (c[0] < bb) & (c[1] > lo) & (c[1] < hi)
        cc = fld(s * ins); M = M + _M.assemble(b, c=cc); blk.append(_L.assemble(b, c=cc)); ar.append(float((cc * b.dx).sum())); mk.append(cc)
    src = [_L.assemble(b, c=fld(((c[0] > a) & (c[0] < bb) & (c[1] < HWIND)) / (2 * HWIND * (bb - a)))) for a, bb in wind]
    C = np.array(blk).T; D = np.array([], int)
    if end: D = b.get_dofs(lambda q: (q[0] > lim - 1e-9) | (q[1] > .05 - 1e-9)).all()
    else:
        fb = FacetBasis(m, ElementTriP2(), facets=m.facets_satisfying(lambda q: (q[0] < 1e-9) | (q[0] > lim - 1e-9) | (q[1] > ZW - 1e-9), boundaries_only=True))
        rim = _L.assemble(fb, c=1.); rim = rim / rim.sum(); D = np.array([0])
    np_ = len(parts); keep = np.setdiff1d(np.arange(b.N + np_), D); out = {p: {} for p in parts}
    for n in solved:
        w = 2 * np.pi * f0 * n; ip, is_ = cur["primary"][n], cur["secondary"][n]
        rhs = 10 * ip * src[0] - 10 * is_ * src[1] + 10 * ip * src[2]
        if not end: rhs = rhs - rhs.sum() * rim
        A = sp.bmat([[K + 1j * w * M, -sp.csr_matrix(C)], [-1j * w * sp.csr_matrix(C.T), sp.diags(ar)]], format="csc")
        X = np.zeros(b.N + np_, complex); X[keep] = spl.spsolve(A[keep][:, keep], np.concatenate([rhs, np.zeros(np_)])[keep])
        u = np.asarray(b.interpolate(X[:b.N]))
        for i, p in enumerate(parts): out[p][n] = float((mk[i] * np.abs(X[b.N + i] - 1j * w * u) ** 2 * b.dx).sum())
    return out


def slit_factor(width, t, s, f):
    """Loss of a bar of finite width against an endless one, both in an axial field."""
    k2 = 2j * np.pi * f * MU0 * s; m = np.arange(1, 802, 2); a = (m * np.pi / width) ** 2; b = (m[:, None] * np.pi / t) ** 2
    mean = 1 - (64 / np.pi ** 4 * k2 / (a + b + k2) / (m ** 2 * m[:, None] ** 2)).sum(); x = t / (np.pi * f * MU0 * s) ** -.5
    d = t / x; P = .5 * 2 * np.pi * f * MU0 * width * t * -np.imag(mean)
    return P / (width / (s * d) * (np.sinh(x) - np.sin(x)) / (np.cosh(x) + np.cos(x)))


def added_loss(de, ph, f0=1e5, scale=1., cur=PH, detail=False, slit=True):
    """W by zone {0: window, 1: corner, 2: end side} for the whole transformer, all harmonics."""
    st, _ = layers(de, ph); pos = {}; d = 0.
    for n, t in st: pos[n] = (d + t / 2, t); d += t
    if not any(n.startswith("m_") for n in pos): return {}
    tot = {0: 0., 1: 0., 2: 0.}; det = {}
    for end in (False, True):
        r = section(de, ph, end, f0, scale, cur)
        for p, v in r.items():
            ns = np.array(sorted(v)); norm = np.array([max(v[n], 1e-12) / abs(cur["primary"][n]) ** 2 for n in ns])
            f = {n: float(np.exp(np.interp(np.log(n), np.log(ns), np.log(norm)))) * abs(cur["primary"][n]) ** 2 for n in ALL}
            dm, t = pos[p]; per = 4 * (HX + HY) + 2 * np.pi * dm
            s = S_CU * (ph.s_print if de.metal == "print" else 1.)
            w = sum(f[n] * (slit_factor(per / 2, t, s, f0 * n) if slit else 1.) for n in ALL); det[(p, end)] = (f[1], w)
            if not end: tot[0] += w * 4 * HY
            else: tot[1] += w * 2 * np.pi * dm * de.cov_metal; tot[2] += w * 4 * HX * de.cov_metal
    return (tot, det) if detail else tot
