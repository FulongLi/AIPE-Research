"""Assembled heat and loss model of topic 005. Lengths in m, temperatures in degC.

Bodies: W, window and end turns, cells (d, s, z): d distance from the centre leg, s along the turn (straight side
in the window, corner, straight side outside the core), z height. C, the core, Cartesian, sharing faces with W.
Sink A uses the upper half (z >= 0, one eighth), sink B both halves (one quarter)."""
from dataclasses import dataclass, field, replace

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

HX, HY, ZW, ZY, OL, XO = .011, .016, .0219, .0332, .013, .03525   # OL: leg to outer leg; XO: half width
DMAX, HWIND = .0125, .0202
BUILD = (.00261008, .00372701, .00261008)
MLT_REF = (.12625, .14742, .16858)
AMB, EMIS, SB = 40., .9, 5.670374e-8
CU_A = .00393
TIF = .15e-3          # drawn interface layer; a draw changes its conductance, not the geometry


@dataclass(frozen=True)
class Phys:
    """Material values, layers and loss factors: one draw."""
    k_cer: float = 175.
    k_cu_print: float = 349.
    s_print: float = .87
    k_cu: float = 401.
    k_al: float = 237.
    k_pack: float = .47
    k_along: float = 154.
    k_fe: float = 4.
    k_film: float = .12
    k_bob: float = .3
    t_if_sheet: float = .15e-3
    t_if_cer: float = .15e-3
    t_if_print: float = .15e-3
    h_air: float = 40.
    h_plate: float = 2000.
    f_core: float = 1.
    f_cu: float = 1.
    e_film: float = 3.5
    e_comp: float = 4.
    e_cer: float = 9.
    k_air: float = .027
    packed: bool = False
    p_dc: tuple = (3.557, 3.636)       # W at 100 degC
    p_prox: tuple = (2.32, 2.45)       # spread turns; packed: (5.74, 2.98)


@dataclass(frozen=True)
class Design:
    """Zero thickness means absent. Positions: inner and outer null, the two P/S gaps."""
    k_comp: float = 3.
    potted: bool = True
    core_plate: float = 0.
    metal: str = "sheet"                # sheet or print
    t_in: float = 0.
    t_out: float = 0.
    t_gap: float = 0.
    over_in: float = 0.                 # overhang beyond the winding end, at most ZW - HWIND
    over_out: float = 0.
    over_gap: float = 0.
    flange: float = 0.                  # metal flange thickness at the winding end (inner and outer part)
    flange_len: float = 0.              # its reach over the primary, share of the build
    t_cer: float = 0.
    over_cer: float = 0.
    cer_print: bool = True
    cov_side: float = 1.                # ceramic cover of the side in the window
    cov_corner: float = 1.
    cov_end: float = 1.
    cov_metal: float = 1.               # metal cover of the end turn
    foot: float = 0.                    # ceramic foot thickness over the winding ends
    ribs: tuple = ()                    # solid share of the ribbed layer from winding end to mid-height, equal lengths given
    rib_len: tuple = ()                 # share of half height per level
    t_rib: float = 0.
    bob: float = 1.3e-3                 # plastic bobbin wall
    al_block: bool = False              # sink B: metal block under the end turns


def table_core(t):
    """Core loss at the design point from topic 001's table, W."""
    return np.interp(t, (25., 50., 70., 90.), (33.9161, 24.9581, 20.4002, 18.2))


def layers(de: Design, ph: Phys):
    """Radial stack: list of (name, thickness, winding index or None)."""
    ti = tc = TIF
    out = []
    if de.t_in > 0: out += [("if_m", ti), ("m_in", de.t_in), ("if_m", ti), ("film", .4e-3)]
    else: out += [("comp", .3e-3), ("bob", de.bob)]
    out.append(("w0", BUILD[0]))
    for g in (1, 2):
        if de.t_gap > 0: out += [("film", .4e-3), ("if_m", ti), (f"m_g{g}", de.t_gap), ("if_m", ti), ("film", .4e-3)]
        elif de.t_cer > 0:
            out += [("if_c", tc), (f"c{g}", de.t_cer)]
            if de.t_rib > 0: out.append((f"r{g}", de.t_rib))
            out.append(("if_c", tc))
        elif de.potted: out.append(("film", .4e-3))
        else: out.append(("film", .2e-3))
        out.append((f"w{g}", BUILD[g]))
    if de.t_out > 0: out += [("film", .4e-3), ("if_m", ti), ("m_out", de.t_out)]
    used = sum(t for _, t in out)
    if used < DMAX - 1e-6: out.append(("rest", DMAX - used))
    return out, used


def capacitance(de, ph):
    """Both P/S gaps as parallel plates, F."""
    st, _ = layers(de, ph); c = 0.; seq = []; d = 0.
    for n, t in st:
        d += t
        if n in ("w0", "w1", "w2"):
            if seq:
                per = 2 * (2 * HX + 2 * HY) + 2 * np.pi * (d - t)
                c += 8.854e-12 * per * 2 * HWIND / sum(seq)
            seq = []
        elif n.startswith("m_"): pass
        elif n.startswith("c"): seq.append(t / (ph.e_cer if n != "comp" else ph.e_comp))
        elif n.startswith("r"): seq.append(t / ph.e_comp if n == "rest" else t / (ph.e_comp + (ph.e_cer - ph.e_comp) * float(np.mean(de.ribs))))
        elif n == "film": seq.append(t / ph.e_film)
        else: seq.append(t / (ph.e_comp if de.potted else 1.))
        if n == "w2": break
    return c


def leakage(de, ph):
    """1-D leakage referred to the primary, H."""
    st, _ = layers(de, ph); at = 0.; L = 0.; d = 0.
    turns = {"w0": 10., "w1": -20., "w2": 10.}
    for n, t in st:
        per = 2 * (2 * HX + 2 * HY) + 2 * np.pi * (d + t / 2)
        if n in turns:
            b = at + turns[n]; L += per * t * (at * at + at * b + b * b) / 3; at = b
        else: L += per * t * at * at
        d += t
    return 4e-7 * np.pi * L / (2 * HWIND)


def refine(edges, hmax, scale=1.):
    out = [edges[0]]
    for a, b in zip(edges[:-1], edges[1:]):
        n = max(1, int(np.ceil((b - a) / hmax / scale - 1e-9)))
        out += list(a + (b - a) * np.arange(1, n + 1) / n)
    return np.array(out)


class Heat:
    """Conductance network of one design; solve() iterates radiation and losses."""

    def __init__(self, de: Design, ph: Phys, sink="A", added=None, scale=1., ideal=False, tool=False, fine=(1., 1., 1., 1.), end_area=1., k_height=.8):
        self.de, self.ph, self.sink, self.tool, self.k_height = de, ph, sink, tool, k_height
        both = sink == "B"
        st, self.used = layers(de, ph)
        kc = de.k_comp if de.potted else ph.k_air
        if ideal: kc_free = 1e5
        # grids; fine: extra factors for d, s, z, core
        f_d, f_s, f_z, f_c = (scale * q for q in fine)
        e = np.concatenate([[0.], np.cumsum([t for _, t in st])]); e[-1] = max(e[-1], DMAX)
        names, dg = [], [0.]
        for (n, t) in st:
            k = max(1, int(np.ceil((5 if n[0] == "w" else 2 if t > .4e-3 else 1) / f_d)))
            dg += list(dg[-1] + t * np.arange(1, k + 1) / k); names += [n] * k
        dg.append(max(OL, dg[-1] + 1e-5)); names.append("clear")
        dg = np.array(dg); names = np.array(names); dd = np.diff(dg); dm = (dg[1:] + dg[:-1]) / 2
        n1, nc, n2 = (max(2, int(round(q / f_s))) for q in (4, 4, 3))
        hw = .0130504 if ph.packed else HWIND; hs = .0186351 if ph.packed else HWIND
        zb = {0., hw, hs, HWIND, ZW}
        for o in (de.over_in, de.over_out, de.over_gap, de.over_cer):
            if 0 < o < ZW - HWIND: zb.add(HWIND + o)
        for f in (de.foot, de.flange):
            if 0 < f < ZW - HWIND: zb.add(HWIND + f)
        if de.ribs:
            for c in np.cumsum(de.rib_len)[:-1]: zb.add(HWIND * (1 - c))
        zp = np.array(sorted(zb)); zp = zp[np.insert(np.diff(zp) > 1e-6, 0, True)]
        zp = refine(zp, 3e-3, f_z)
        zg = np.concatenate([-zp[:0:-1], zp]) if both else zp
        dz = np.diff(zg); za = np.abs((zg[1:] + zg[:-1]) / 2)
        nd, ns, nz = len(dd), n1 + nc + n2, len(dz)
        zone = np.array([0] * n1 + [1] * nc + [2] * n2)
        def ds(d):
            d = np.atleast_1d(d)
            return np.where(zone[None] == 1, d[:, None] * np.pi / 2 / nc, np.where(zone[None] == 0, HY / n1, HX / n2))
        dsm = ds(dm)
        # conductivities
        K = np.full((3, nd, ns, nz), kc if not ideal else kc_free)
        q = np.zeros((nd, ns, nz)); part = np.zeros((nd, ns, nz), int); wid = -np.ones((nd, ns, nz), int)
        cov_m = np.array([1., de.cov_metal, de.cov_metal])[zone]; cov_c = np.array([de.cov_side, de.cov_corner, de.cov_end])[zone]
        k_m = ph.k_cu if de.metal == "sheet" else ph.k_cu_print
        def put(i, zmask, k, cov):
            """Part with cover next to compound: in parallel in every direction."""
            for s in range(ns): K[:, i, s, zmask] = cov[s] * k + (1 - cov[s]) * (kc if not ideal else kc_free)
        self.metal = {}
        for i, n in enumerate(names):
            if n[0] == "w" :
                w = int(n[1]); hh = hw if w != 1 else hs; m = za < hh; fill = ((.0130504 if w != 1 else .0186351) / hh)
                kk = ph.k_pack; gapk = kc if not ideal else 1e5
                K[0][i][:, m] = kk * fill + (kc if de.potted else ph.k_air) * (1 - fill)
                K[2][i][:, m] = 1 / (fill / kk + (1 - fill) / (kc if de.potted else ph.k_air))
                K[1][i][:, m] = ph.k_along * fill
                wid[i][:, m] = w
            elif ideal: continue
            elif n in ("if_m", "if_c"):
                t = (ph.t_if_sheet if de.metal == "sheet" else ph.t_if_print) if n == "if_m" else (ph.t_if_print if de.cer_print else ph.t_if_cer)
                K[0, i][:, za < HWIND] = kc * TIF / t
            elif n == "film": K[:, i][:, :, za < HWIND + .5e-3] = ph.k_film
            elif n == "bob": K[:, i] = ph.k_bob
            elif n in ("m_in", "m_out", "m_g1", "m_g2"):
                o = {"m_in": de.over_in, "m_out": de.over_out}.get(n, de.over_gap)
                m = za < HWIND + max(o, de.flange if n in ("m_in", "m_out") else 0) + 1e-9; put(i, m, k_m, cov_m); part[i][:, m] = 1
            elif n in ("c1", "c2"): put(i, za < HWIND + max(de.over_cer, de.foot) + 1e-9, ph.k_cer, cov_c)
            elif n in ("r1", "r2"):
                b = HWIND * (1 - np.concatenate([[0.], np.cumsum(de.rib_len)]))
                for j, f in enumerate(de.ribs):
                    m = (za < (b[j] if j else HWIND + de.over_cer + 1e-9)) & (za > b[j + 1])
                    kz = f * ph.k_cer + (1 - f) * kc
                    for s in range(ns):
                        K[0, i, s, m] = K[2, i, s, m] = cov_c[s] * kz + (1 - cov_c[s]) * kc
                        K[1, i, s, m] = 1 / (f / ph.k_cer + (1 - f) / kc)
        if de.foot > 0 and not ideal:
            m = (za > HWIND) & (za < HWIND + de.foot)
            for i in range(nd):
                if names[i] != "clear" and part[i].max() == 0: put(i, m, ph.k_cer, cov_c)
        if de.flange > 0 and not ideal:
            m = (za > HWIND) & (za < HWIND + de.flange)
            for i, n in enumerate(names):
                near = (n == "w0" and dg[i + 1] <= self._edge(st, "w0")[0] + de.flange_len * BUILD[0] + 1e-9 and de.t_in > 0) or \
                       (n == "w2" and dg[i] >= self._edge(st, "w2")[1] - de.flange_len * BUILD[2] - 1e-9 and de.t_out > 0) or \
                       (n in ("if_m", "film") and ((de.t_in > 0 and dg[i] < self._edge(st, "w0")[0]) or (de.t_out > 0 and dg[i] >= self._edge(st, "w2")[1] - 1e-9)))
                if near: put(i, m, k_m, cov_m); part[i][:, m] = 1
        if tool: self._tool(K, names, za, hw)
        # clear zone exists only inside the window
        K[np.ix_(range(3), names == "clear", zone > 0, range(nz))] = 0
        ex = np.ones((nd, ns, nz), bool); ex[np.ix_(names == "clear", zone > 0, np.ones(nz, bool))] = False
        vol = dd[:, None, None] * dsm[:, :, None] * dz[None, None, :]
        self.wid, self.part, self.vol, self.names, self.zone, self.za = wid, part, vol, names, zone, za
        # core grid
        xl = np.concatenate([[0.], np.cumsum(np.full(n2, HX / n2))]); xg = np.concatenate([xl, HX + dg[1:]]); xg[-1] = HX + OL
        no = max(2, int(round(3 / f_c))); xg = np.concatenate([xg, np.linspace(HX + OL, XO, no + 1)[1:]])
        ny = max(2, int(round(3 / f_c))); top = np.linspace(ZW, ZY, ny + 1)[1:]
        tp = de.core_plate
        zc = np.concatenate([-top[::-1], zg, top]) if both else np.concatenate([zg, top])
        if tp > 0:
            xg = np.concatenate([xg, [XO + TIF, XO + TIF + tp]])
            zc = np.concatenate([zc, [ZY + TIF, ZY + TIF + tp]])
            if both: zc = np.concatenate([[-ZY - TIF - tp, -ZY - TIF], zc])
        dx, dzc = np.diff(xg), np.diff(zc); xm, zcm = (xg[1:] + xg[:-1]) / 2, (zc[1:] + zc[:-1]) / 2
        nx, nzc = len(dx), len(dzc); X, Z = np.meshgrid(xm, np.abs(zcm), indexing="ij")
        fe = (X < XO) & (Z < ZY) & ~((X > HX) & (X < HX + OL) & (Z < ZW))
        kC = np.where(fe, ph.k_fe, 0.)
        if tp > 0:
            kC = np.where(((X > XO) | (Z > ZY)), (kc if de.potted else ph.k_air) * TIF / ph.t_if_sheet, kC); kC = np.where((X > XO + TIF) | (Z > ZY + TIF), ph.k_al, kC)
        exC = kC > 0
        # unknowns
        idW = -np.ones(ex.shape, int); idW[ex] = np.arange(ex.sum()); N = ex.sum()
        idC = -np.ones((nx, n1, nzc), int); e3 = np.repeat(exC[:, None], n1, 1); idC[e3] = N + np.arange(e3.sum()); N += e3.sum()
        self.N, self.idW, self.idC = N, idW, idC
        rows, cols, vals = [], [], []
        def link(a, b, g):
            a, b, g = np.broadcast_arrays(a, b, g); ok = (a >= 0) & (b >= 0) & (g > 0)
            a, b, g = a[ok], b[ok], g[ok]; rows.extend([a, b, a, b]); cols.extend([a, b, b, a]); vals.extend([g, g, -g, -g])
        with np.errstate(divide="ignore", invalid="ignore"):
            R = lambda L, k, A: np.where((k > 0) & (A > 0), L / (2 * np.where(k > 0, k, 1) * np.where(A > 0, A, 1)), np.inf)
            ser = lambda a, b: np.where(np.isfinite(a + b), 1 / (a + b), 0.)
            # W: d
            Af = ds(dg)[:, :, None] * dz[None, None]
            r1 = R(dd[:-1, None, None], K[0][:-1], Af[1:-1]); r2 = R(dd[1:, None, None], K[0][1:], Af[1:-1]); link(idW[:-1], idW[1:], ser(r1, r2))
            A = dd[:, None, None] * dz[None, None] * np.ones((1, ns, 1)); r = R(dsm[:, :, None], K[1], A); link(idW[:, :-1], idW[:, 1:], ser(r[:, :-1], r[:, 1:]))
            A = dd[:, None, None] * dsm[:, :, None] * np.ones((1, 1, nz)); r = R(dz[None, None], K[2], A); link(idW[:, :, :-1], idW[:, :, 1:], ser(r[:, :, :-1], r[:, :, 1:]))
            # core
            dy = HY / n1; kc3 = np.repeat(kC[:, None], n1, 1)
            A = dy * dzc[None, None] * np.ones((nx, n1, 1)); rxC = R(dx[:, None, None], kc3, A); link(idC[:-1], idC[1:], ser(rxC[:-1], rxC[1:]))
            A = dx[:, None, None] * dzc[None, None] * np.ones((1, n1, 1)); ryC = R(dy, kc3, A); link(idC[:, :-1], idC[:, 1:], ser(ryC[:, :-1], ryC[:, 1:]))
            A = dx[:, None, None] * dy * np.ones((1, n1, nzc)); rzC = R(dzc[None, None], kc3, A); link(idC[:, :, :-1], idC[:, :, 1:], ser(rzC[:, :, :-1], rzC[:, :, 1:]))
            # W to core
            z0 = np.searchsorted(zc, zg[0] - 1e-9); sl = slice(z0, z0 + nz); jl = n2 - 1
            rd0 = R(dd[0], K[0][0], Af[0]); rdn = R(dd[-1], K[0][-1], Af[-1])
            link(idW[0, :n1], idC[jl][:, sl], ser(rd0[:n1], rxC[jl][:, sl]))
            side2 = np.arange(n1 + nc, ns); xi = n2 - 1 - (side2 - n1 - nc)
            link(idW[0, side2], idC[xi][:, -1, sl], ser(rd0[side2], ryC[xi][:, -1, sl]))
            jo = n2 + nd; link(idW[-1, :n1], idC[jo][:, sl], ser(rdn[:n1], rxC[jo][:, sl]))
            A = dd[:, None] * dy * np.ones((1, n1)); ix = n2 + np.arange(nd)
            if not tool:
                link(idW[:, :n1, -1], idC[ix][:, :, z0 + nz], ser(R(dz[-1], K[2][:, :n1, -1], A), rzC[ix][:, :, z0 + nz]))
                if both: link(idW[:, :n1, 0], idC[ix][:, :, z0 - 1], ser(R(dz[0], K[2][:, :n1, 0], A), rzC[ix][:, :, z0 - 1]))
        self.rows, self.cols, self.vals = map(np.concatenate, (rows, cols, vals))
        # surfaces: (node, area, inner resistance)
        sf = []
        def face(ids, area, r): 
            ids, area, r = np.broadcast_arrays(ids, area, r); ok = (ids >= 0) & np.isfinite(r) & (area > 0); sf.append((ids[ok], area[ok], r[ok]))
        last = np.where(names != "clear")[0][-1]
        if not de.potted:
            last = np.where(names == "w2")[0][-1]
        out = zone > 0
        zf = np.ones(nz, bool) if de.potted else wid[last, 0] >= 0
        face(idW[last][np.ix_(out, zf)], Af[last + 1][np.ix_(out, zf)] * end_area, R(dd[last], K[0][last], Af[last + 1])[np.ix_(out, zf)])
        AT = dd[:, None] * dsm
        if de.potted:
            face(idW[:, out, -1], AT[:, out], R(dz[-1], K[2][:, out, -1], AT[:, out]))
        x_top = nx - 1; face(idC[x_top], dy * dzc[None], rxC[x_top])
        yf = np.isfinite(ryC[:, -1]) & fe; face(np.where(yf, idC[:, -1], -1), dx[:, None] * dzc[None], ryC[:, -1])
        face(idC[:, :, -1], dx[:, None] * dy, rzC[:, :, -1])
        self.air = [np.concatenate(v) for v in zip(*sf)]; self.cold = None
        if both:
            sf.clear(); face(idC[:, :, 0], dx[:, None] * dy, rzC[:, :, 0]); 
            if de.potted:
                kf = ph.k_al if de.al_block else kc
                ex_r = (ZY - ZW) / kf + ((.4e-3 / ph.k_film + ph.t_if_sheet / kc) if de.al_block else 0.)
                if ideal: ex_r = 0.
                a = AT[:, out]; face(idW[:, out, 0], a, R(dz[0], K[2][:, out, 0], a) + np.where(a > 0, ex_r / np.where(a > 0, a, 1), np.inf))
            self.cold = [np.concatenate(v) for v in zip(*sf)]
        self.sym = 4 if both else 8
        feV = np.where(fe, 1., 0.)[:, None] * dx[:, None, None] * dy * dzc[None, None] * np.ones((1, n1, 1)); self.feV = feV
        self.fe_id = idC[feV > 0]; self.fe_v = feV[feV > 0]
        self.added = added or {}

    @staticmethod
    def _edge(st, name):
        d = 0.
        for n, t in st:
            if n == name: return d, d + t
            d += t

    def _tool(self, K, names, za, hw):
        """Paths of the AIPE tool only: leg, winding, winding, winding."""
        ph = self.ph
        for i, n in enumerate(names):
            if n in ("rest", "clear"): K[:, i] = 0
            elif n[0] != "w": K[1:, i] = 1e-9; K[0, i][:, za > hw] = 0
            else:
                w = int(n[1]); m = za < (hw if w != 1 else .0186351); K[0, i][:, m] = .8; K[2, i][:, m] = self.k_height
                K[:, i][:, :, ~m] = 0
        K[0][names == "comp"] = np.where(K[0][names == "comp"] > 0, .03, 0)

    def solve(self, tol=.02, fixed=None):
        ph, N = self.ph, self.N; T = np.full(N, 80.); G0 = sp.csr_matrix((self.vals, (self.rows, self.cols)), shape=(N, N))
        wsec = [(self.wid == w) & (self.idW >= 0) for w in range(3)]; ids = [self.idW[m] for m in wsec]; v = [self.vol[m] for m in wsec]
        lead = MLT_REF[0] / (MLT_REF[0] + MLT_REF[2]); share = (lead, 1., 1 - lead); wind = (0, 1, 0)
        mask = {z: (self.part > 0) & (self.zone[None, :, None] == z) for z in (0, 1, 2)}
        for it in range(40):
            q = np.zeros(N); tc = float((T[self.fe_id] * self.fe_v).sum() / self.fe_v.sum())
            pc = (table_core(tc) * ph.f_core) if fixed is None else fixed[0]
            q[self.fe_id] += pc / self.sym * self.fe_v / self.fe_v.sum(); pw = 0.
            for w in range(3):
                tw = float((T[ids[w]] * v[w]).sum() / v[w].sum()); r = (1 + CU_A * (tw - 20)) / (1 + CU_A * 80)
                p = ph.f_cu * (ph.p_dc[wind[w]] * r + ph.p_prox[wind[w]] / r) * share[w] if fixed is None else fixed[1 + wind[w]] * share[w]
                q[ids[w]] += p / self.sym * v[w] / v[w].sum(); pw += p
            pa = 0.
            for z, p in self.added.items():           # W per region for the whole transformer
                m = mask[z]; vv = self.vol[m]
                if vv.sum() > 0: q[self.idW[m]] += p / self.sym * vv / vv.sum(); pa += p
            diag = np.full(N, 1e-9)              # keeps unconnected, unheated cells defined
            for k, (i, a, r) in enumerate((self.air,) if self.cold is None else (self.air, self.cold)):
                if k == 0:
                    ts = T[i] if it == 0 else self._ts
                    h = ph.h_air + EMIS * SB * ((ts + 273.15) ** 2 + (AMB + 273.15) ** 2) * (ts + AMB + 546.3)
                    g = 1 / (r + 1 / (h * a)); ga, ia = g, i
                else: g = cold = 1 / (r + 1 / (ph.h_plate * a))
                np.add.at(diag, i, g); np.add.at(q, i, g * AMB)
            new = spl.spsolve((G0 + sp.diags(diag)).tocsc(), q)
            i, a, r = self.air; self._ts = new[i] - ga * (new[i] - AMB) * r
            step = np.abs(new - T).max(); T = new
            if step < tol: break
        self.T, self.iterations = T, it + 1
        wt = [float(T[i].max()) for i in ids]
        flow_air = float((ga * (T[self.air[0]] - AMB)).sum() * self.sym)
        return dict(hot=max(max(wt), float(T[self.fe_id].max())), windings=wt, core_max=float(T[self.fe_id].max()), core_mean=tc,
                    core_W=float(pc), copper_W=float(pw), added_W=float(pa), air_W=flow_air, balance=float(pc + pw + pa - flow_air - (0 if self.cold is None else (cold * (T[self.cold[0]] - AMB)).sum() * self.sym)),
                    iterations=it + 1)
