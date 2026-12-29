"""Reduced sink model, prototype: porous block on a solid base, separate metal and air temperatures, real footprints.

Half sink (symmetry at y = 0). x flow, y width, z height. Every fin-zone cell carries its own closure: open share eps,
metal conductivity (kx, ky, kz), wetted area per volume a, film coefficient h, and drag -dp/dx_i = (A_i + B_i |v|) v_i
on the approach velocity v. The pressure drop is scaled until flow times pressure drop equals the given air power.
The plate-fin closure here uses textbook correlations and is only for timing and for a check against the AIPE model;
the closures of the study come from unit-cell CFD.
"""
import json, sys, time
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve

RHO, MU, CP, PR = 1.10, 1.95e-5, 1007., 0.706
KF = MU * CP / PR
LX, LY, H = .100, .050, .046
P_HALF = 2 * 17.446227058701883
FOOT = [((.025, .025), (.020, .016)), ((.075, .025), (.020, .016))]  # centre (x, y), size (x, y), m


def faces(n, dx):
    """Index pairs of neighbours along each axis for an (nx, ny, nz) box."""
    idx = np.arange(np.prod(n)).reshape(n)
    return [(idx[:-1].ravel(), idx[1:].ravel()), (idx[:, :-1].ravel(), idx[:, 1:].ravel()), (idx[:, :, :-1].ravel(), idx[:, :, 1:].ravel())]


def laplace(n, pairs, g):
    N = int(np.prod(n)); M = sp.coo_matrix((N, N))
    r, c, v = [], [], []
    for (i, j), gg in zip(pairs, g):
        r += [i, j, i, j]; c += [i, j, j, i]; v += [gg, gg, -gg, -gg]
    return sp.coo_matrix((np.concatenate(v), (np.concatenate(r), np.concatenate(c))), shape=(N, N)).tocsr()


def solve(clo, tb, k, air_power, grid=(24, 12, 3, 8)):
    nx, ny, nb, nf = grid
    dx, dy, dzb, dzf = LX / nx, LY / ny, tb / nb, (H - tb) / nf
    n = (nx, ny, nf)
    c = {q: np.broadcast_to(np.asarray(v, float), n).copy() for q, v in clo(nx, ny, nf).items()}
    pr = faces(n, None)
    area = [dy * dzf, dx * dzf, dx * dy]; d = [dx, dy, dzf]
    half = lambda a, i, j: 2 / (1 / a.ravel()[i] + 1 / a.ravel()[j])
    x0 = np.arange(ny * nf); x1 = x0 + (nx - 1) * ny * nf
    speed = np.full(n, 2.0); dp = 30.0
    for it in range(60):  # Picard on the drag, with the pressure drop scaled to the air power
        mob = [1 / (c["A" + a] + c["B" + a] * speed) for a in "xyz"]
        g = [half(mob[m], *pr[m]) * area[m] / d[m] for m in range(3)]
        gi, go = 2 * mob[0].ravel()[x0] * area[0] / dx, 2 * mob[0].ravel()[x1] * area[0] / dx
        K = laplace(n, pr, g)
        D = np.zeros(K.shape[0]); D[x0] += gi; D[x1] += go
        b = np.zeros(K.shape[0]); b[x0] = gi * dp
        p = spsolve((K + sp.diags(D)).tocsc(), b)
        fl = [g[m] * (p[pr[m][0]] - p[pr[m][1]]) for m in range(3)]
        fin, fout = gi * (dp - p[x0]), go * p[x1]
        Q = fin.sum()
        v2 = np.zeros(K.shape[0])
        for m in range(3):
            s = np.zeros(K.shape[0]); np.add.at(s, pr[m][0], fl[m] / 2); np.add.at(s, pr[m][1], fl[m] / 2)
            if m == 0:
                s[x0] += fin / 2; s[x1] += fout / 2
            v2 += (s / area[m]) ** 2
        new = np.sqrt(v2).reshape(n)
        change = abs(new - speed).max() / new.max() + abs(Q * dp / (air_power / 2) - 1)
        if change < 1e-4:
            break
        speed = .5 * (speed + new)
        dp *= (air_power / 2 / (Q * dp)) ** .4
    # temperatures: metal (base and fin zone), then air by upwind differences
    ns = (nx, ny, nb + nf); dz = np.r_[np.full(nb, dzb), np.full(nf, dzf)]
    kk = [np.concatenate([np.full((nx, ny, nb), k), c["k" + a]], axis=2) for a in "xyz"]
    ps = faces(ns, None); Z = np.broadcast_to(dz, ns)
    gs = []
    for m, (i, j) in enumerate(ps):
        if m < 2:
            gs.append(half(kk[m], i, j) * Z.ravel()[i] * (dy if m == 0 else dx) / d[m])
        else:
            gs.append(dx * dy / (Z.ravel()[i] / 2 / kk[2].ravel()[i] + Z.ravel()[j] / 2 / kk[2].ravel()[j]))
    S = laplace(ns, ps, gs); Ns, Nf = S.shape[0], int(np.prod(n))
    ids = np.arange(Ns).reshape(ns)[:, :, nb:].ravel()
    ha = (c["h"] * c["a"]).ravel() * dx * dy * dzf
    mc = RHO * CP
    r, cc, v = [np.arange(Nf)], [np.arange(Nf)], [ha.copy()]
    for (i, j), f in zip(pr, fl):
        up, dn = np.where(f > 0, i, j), np.where(f > 0, j, i)
        r += [dn, dn]; cc += [dn, up]; v += [mc * abs(f), -mc * abs(f)]
    r.append(x0); cc.append(x0); v.append(mc * fin)
    F = sp.coo_matrix((np.concatenate(v), (np.concatenate(r), np.concatenate(cc))), shape=(Nf, Nf)).tocsr()
    C = sp.coo_matrix((ha, (ids, np.arange(Nf))), shape=(Ns, Nf)).tocsr()
    Sd = np.zeros(Ns); Sd[ids] = ha
    A = sp.bmat([[S + sp.diags(Sd), -C], [-C.T, F]]).tocsc()
    ex, ey = np.arange(nx + 1) * dx, np.arange(ny + 1) * dy
    over = lambda e, lo, hi: np.clip(np.minimum(e[1:], hi) - np.maximum(e[:-1], lo), 0, None)
    W = [np.outer(over(ex, q[0][0] - q[1][0] / 2, q[0][0] + q[1][0] / 2), over(ey, q[0][1] - q[1][1] / 2, q[0][1] + q[1][1] / 2)) for q in FOOT]
    b = np.zeros(Ns + Nf); low = np.arange(Ns).reshape(ns)[:, :, 0]
    for w in W:
        b[low.ravel()] += (w / w.sum()).ravel() * P_HALF / len(W)
    T = spsolve(A, b)
    q = sum(w / w.sum() * P_HALF / len(W) for w in W) / (dx * dy)
    Tface = T[low] + q * dzb / 2 / k
    R = max((w * Tface).sum() / w.sum() for w in W) / (2 * P_HALF)
    out = (fout * T[Ns:][x1]).sum() * mc
    return {"R": R, "flow_L_per_s": 2 * Q * 1e3, "dp_Pa": dp, "air_heating": 1 / (mc * 2 * Q), "energy_error": out / P_HALF - 1, "picard": it}


def plate(t, b, k, tb):
    """Plate-fin closure: Shah-London local Nusselt number and apparent friction, inlet and outlet loss spread over the length."""
    Lp, s, Dh = LX, t + b, 2 * b
    eps = b / s

    def clo(nx, ny, nf):
        U = 2.4 / eps  # developing terms are weak functions of speed: one reference speed is enough for a prototype
        Re = RHO * U * Dh / MU
        xs = (np.arange(nx) + .5) * Lp / nx / (Dh * Re * PR)
        nu = np.where(xs < 1e-3, 1.233 * xs ** (-1 / 3) + .4, 7.541 + 6.874 * (1e3 * xs) ** -.488 * np.exp(-245 * xs))
        lp = Lp / (Dh * Re)
        fapp = np.sqrt((3.44 / np.sqrt(lp)) ** 2 + 24 ** 2)
        loss = .42 * (1 - eps ** 2) + (1 - eps ** 2) ** 2
        return {"eps": eps, "kx": k * (1 - eps), "ky": 1e-3, "kz": k * (1 - eps), "a": 2 / s,
                "h": (nu * KF / Dh)[:, None, None], "Ax": 2 * fapp * MU / Dh ** 2 / eps, "Bx": loss * RHO / 2 / eps ** 2 / Lp,
                "Ay": 1e9, "By": 0., "Az": 12 * MU / b ** 2 / eps, "Bz": 0.}
    return clo


if __name__ == "__main__":
    rows = []
    for grid in ((12, 6, 2, 5), (24, 12, 3, 8), (48, 24, 5, 14)):
        t0 = time.time()
        r = solve(plate(1.00e-3, 1.80e-3, 168., 7.31e-3), 7.31e-3, 168., .358, grid)
        r.update(grid=grid, seconds=time.time() - t0)
        rows.append(r); print({a: (round(b, 5) if isinstance(b, float) else b) for a, b in r.items()})
    if len(sys.argv) > 1:
        json.dump(rows, open(sys.argv[1], "w"), indent=1, default=float)
