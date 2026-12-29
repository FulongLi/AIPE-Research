"""Route B solver: 2-D magnetoquasistatics with moving matter, frame K.

Unknowns: A_z(x, y, t) on a mesh whose nodes move with velocity w (w = v_g on the
outlines), and the axial potential gradients g_s, g_l of shell and lead.

  J/sigma = -(dA/dt|node + (v_m - w).grad A) - g_k + E0
  curl(nu curl A) = J
  net current of shell = I, of lead = -I, (g_s - g_l) L = R_m I

Time stepping: two-stage, stiffly accurate, L-stable SDIRK (order 2). The three
circuits share one factorisation (2x2 Schur complement for g).
"""
import json
import math
import sys
import time

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sla
import ngsolve as ng
from netgen.occ import Circle, Glue, OCCGeometry, Pnt

MU0 = 1.257e-6
RI, RO, MUR, SIG_S = 6.1e-3, 10e-3, 9500.0, 2.07
XL, RL, SIG_L = -20e-3, 1e-3, 1e5
LEN, BINF, V = 0.279, 45e-6, 354.0
RMS = {"open": math.inf, "R0": 0.0, "R683": 683.0}
R_RIGID = 0.04
GAM = 1 - 1 / math.sqrt(2)


def make_mesh(h_shell, h_lead, r_out, solid=False):
    o = Circle((0, 0), RO).Face()
    outer = Circle((0, 0), r_out).Face()
    outer.edges.name = "far"
    ld = Circle((XL, 0), RL).Face()
    rigid = Circle((0, 0), R_RIGID).Face()
    parts = []
    if solid:
        shell = o
    else:
        bore = Circle((0, 0), RI).Face()
        shell = o - bore
        bore.faces.name = "air"
        bore.faces.maxh = 4 * h_shell
        parts.append(bore)
    shell.faces.name = "shell"
    shell.faces.maxh = h_shell
    ld.faces.name = "lead"
    ld.faces.maxh = h_lead
    near = rigid - o - ld
    near.faces.name = "air"
    near.faces.maxh = 8 * h_shell
    far = outer - rigid
    far.faces.name = "farair"
    geo = OCCGeometry(Glue(parts + [shell, ld, near, far]), dim=2)
    m = ng.Mesh(geo.GenerateMesh(maxh=r_out / 6, grading=0.3))
    m.Curve(4)
    return m


def csr(mat):
    val, col, ptr = (np.array(a) for a in mat.CSR())      # copies: mat is temporary
    return sp.csr_matrix((val, col, ptr), shape=(mat.height, mat.width))


class Case:
    def __init__(self, mesh, vm, vg, e0, sig_s=SIG_S, order=4, deform=False,
                 r_out=2.0, solid=False):
        self.mesh, self.vm, self.w, self.e0 = mesh, vm, vg, e0
        self.deform, self.r_out = deform, r_out
        self.sig_s = sig_s
        fes = self.fes = ng.H1(mesh, order=order, dirichlet="far")
        u, w_ = fes.TnT()
        self.u, self.wt = u, w_
        cond = mesh.Materials("shell|lead")
        slip = ng.Parameter(vm - vg)
        self.nu = mesh.MaterialCF({"shell": 1 / (MU0 * MUR)}, default=1 / MU0)
        self.sig = mesh.MaterialCF({"shell": sig_s, "lead": SIG_L}, default=0)
        self.M = csr(ng.BilinearForm(self.sig * u * w_ * ng.dx(cond)).Assemble().mat)
        self.C = csr(ng.BilinearForm(self.sig * slip * ng.grad(u)[1] * w_
                                     * ng.dx(cond)).Assemble().mat)
        self.S = self.stiff()
        self.B, self.Cb, self.area, G = [], [], [], []
        for n, s in (("shell", sig_s), ("lead", SIG_L)):
            r = mesh.Materials(n)
            self.B.append(self.vec(s * w_ * ng.dx(r)))
            self.Cb.append(self.vec(s * slip * ng.grad(w_)[1] * ng.dx(r)))
            a = ng.Integrate(ng.CF(1), mesh, definedon=r, order=8)
            self.area.append(a)
            G.append(s * a)
        self.B, self.Cb, self.G = np.array(self.B).T, np.array(self.Cb).T, np.array(G)
        self.free = np.array(list(fes.FreeDofs()), dtype=bool)
        gf = ng.GridFunction(fes)
        gf.Set(ng.y)
        self.yv = np.array(gf.vec)
        gf.Set(ng.y, definedon=mesh.Boundaries("far"))
        self.ybnd = np.array(gf.vec)
        gf.Set(ng.CF(1), definedon=mesh.Boundaries("far"))
        self.onebnd = np.array(gf.vec)
        self.indof = np.array(list(fes.GetDofs(cond)), dtype=bool)
        self.gA, self.gk = ng.GridFunction(fes), ng.GridFunction(fes)
        if deform:
            vf = ng.VectorH1(mesh, order=3)
            rr = ng.sqrt(ng.x**2 + ng.y**2)
            fac = ng.IfPos(R_RIGID - rr, 1, (r_out - rr) / (r_out - R_RIGID))
            self.gd1, self.gd = ng.GridFunction(vf), ng.GridFunction(vf)
            self.gd1.Set(ng.CF((0, fac)))
        self.setup_post()

    def vec(self, form):
        return np.array(ng.LinearForm(form).Assemble().vec)

    def stiff(self):
        return csr(ng.BilinearForm(self.nu * ng.grad(self.u) * ng.grad(self.wt)
                                   * ng.dx).Assemble().mat)

    def bnd(self, t):
        """A = Binf*y in K on the far boundary (moving with w unless deform)."""
        if self.deform:
            return BINF * self.ybnd
        return BINF * (self.ybnd + self.w * t * self.onebnd)

    def factor(self, P, gdt):
        f = self.free
        Pff = P[f][:, f].tocsc()
        self.Pfd = P[f][:, ~f]
        self.lu = sla.splu(Pff, permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.01,
                           options=dict(SymmetricMode=True))
        Z = np.zeros_like(self.B)
        Z[f] = self.lu.solve(self.B[f])
        self.Z = Z
        self.row = (self.B / gdt if gdt else 0 * self.B) + self.Cb
        self.Q = np.diag(self.G) - self.row.T @ Z

    def solve_g(self, alpha, rm):
        """alpha - Q g = (I, -I)."""
        if math.isinf(rm):
            return np.linalg.solve(self.Q, alpha), 0.0
        K = np.zeros((3, 3))
        K[:2, :2] = self.Q
        K[0, 2], K[1, 2] = 1, -1
        K[2] = [LEN, -LEN, -rm]
        s = np.linalg.solve(K, np.append(alpha, 0.0))
        return s[:2], s[2]

    def solve_u(self, rhs, r, gdt, ub, rm):
        f = self.free
        U0 = ub.copy()
        b = (rhs + self.e0 * self.B.sum(axis=1))[f] - self.Pfd @ ub[~f]
        U0[f] = self.lu.solve(b)
        al = self.e0 * self.G - self.row.T @ U0
        if gdt:
            al = al + self.B.T @ r / gdt
        g, cur = self.solve_g(al, rm)
        return U0 - self.Z @ g, g, cur

    def steady(self, rm=math.inf):
        """dA/dt|node = 0: only a cross-check of the time march (w = 0)."""
        self.factor((self.S + self.C).tocsr(), 0)
        U, g, cur = self.solve_u(np.zeros(len(self.yv)), None, 0, self.bnd(0), rm)
        return U, g, cur

    def march(self, starts, circuits, nstep=40, nlev=10, tend=50e-6, every=4, log=None):
        dt = tend / (nstep * (2**nlev - 1))
        runs = {}
        for s in starts:
            for c in circuits:
                u0 = BINF * self.yv
                if s == "zero":
                    u0 = np.where(self.indof, 0.0, u0)
                runs[s, c] = dict(u=u0.copy(), hist=[], terms=[])
        t, n = 0.0, 0
        for lev in range(nlev):
            gdt = GAM * dt
            if not self.deform:
                self.factor((self.M / gdt + self.S + self.C).tocsr(), gdt)
            for _ in range(nstep):
                k1 = {}
                for st, ts in ((0, t + gdt), (1, t + dt)):
                    if self.deform:
                        self.gd.vec.data = self.w * ts * self.gd1.vec
                        self.mesh.SetDeformation(self.gd)
                        S = self.stiff()
                        self.mesh.UnsetDeformation()
                        self.factor((self.M / gdt + S + self.C).tocsr(), gdt)
                    ub = self.bnd(ts)
                    for key, q in runs.items():
                        r = q["u"] if st == 0 else q["u"] + (1 - GAM) * dt * k1[key]
                        U, g, cur = self.solve_u(self.M @ r / gdt, r, gdt, ub, RMS[key[1]])
                        k = (U - r) / gdt
                        if st == 0:
                            k1[key] = k
                        else:
                            q["new"] = (U, k, g, cur)
                t += dt
                n += 1
                for key, q in runs.items():
                    q["u"], q["k"], q["g"], q["I"] = q["new"]
                    ej = -(self.B[:, 0] @ q["k"] + self.Cb[:, 0] @ q["u"]) / self.G[0] \
                        - q["g"][0] + self.e0
                    q["hist"].append([t, LEN * (q["g"][0] - q["g"][1]), q["I"], ej * LEN])
                    if n % every == 0 or n == 1:
                        q["terms"].append([t] + self.terms(q["u"], q["k"]))
            dt *= 2
        return runs

    # ---- post-processing in the wall ----
    def setup_post(self):
        m = self.mesh
        A, k = self.gA, self.gk
        H = A.Operator("hesse")
        gA, gk = ng.grad(A), ng.grad(k)
        vm, w = self.vm, self.w
        cu = lambda sx, sy: (sy, -sx)               # curl of s*z
        self.t1 = [-a for a in cu(gk[0] - w * H[0, 1], gk[1] - w * H[1, 1])]
        self.t2 = list(cu(-vm * H[0, 1], -vm * H[1, 1]))
        self.t3 = list(cu(-gk[0] - (vm - w) * H[0, 1], -gk[1] - (vm - w) * H[1, 1]))
        self.e = -k - (vm - w) * gA[1]
        self.jamp = -(H[0, 0] + H[1, 1]) / (MU0 * MUR)
        ir = ng.IntegrationRule(ng.TRIG, 8)
        reg = m.Materials("shell")
        self.pts = m.MapToAllElements(ir, reg)
        # weights: rule weight times Jacobian determinant
        els = sum(1 for e in m.Elements(ng.VOL) if e.mat == "shell")
        J = ng.specialcf.JacobianMatrix(2)
        self.wq = np.tile(np.array(ir.weights), els) * np.abs(ng.Det(J)(self.pts)).ravel()
        self.allcf = ng.CF(tuple(self.t1 + self.t2 + self.t3 + [self.e, self.jamp]))
        self.xy = ng.CF((ng.x, ng.y))(self.pts)

    def terms(self, U, k):
        """rms and max over the wall of |T1|, |T2|, |T3| (T/s)."""
        self.gA.vec.FV().NumPy()[:] = U
        self.gk.vec.FV().NumPy()[:] = k
        a = self.allcf(self.pts)
        out = []
        for i in (0, 2, 4):
            s = a[:, i]**2 + a[:, i + 1]**2
            out += [math.sqrt(self.wq @ s / self.wq.sum()), math.sqrt(s.max())]
        return out

    def current_map(self, U, k, g):
        self.gA.vec.FV().NumPy()[:] = U
        self.gk.vec.FV().NumPy()[:] = k
        a = self.allcf(self.pts)
        s = self.sig_s
        j = s * (a[:, 6] - g[0] + self.e0)
        ja = a[:, 7]
        W = self.wq / self.wq.sum()
        jmean, jrms = float(W @ j), float(math.sqrt(W @ j**2))
        th = np.arctan2(self.xy[:, 1], self.xy[:, 0])
        four = {}
        for m in range(5):
            f = 1 if m == 0 else 2
            four[f"m{m}"] = [float(f * (W @ (j * np.cos(m * th)))),
                             float(f * (W @ (j * np.sin(m * th))))]
        cf = s * (self.e - g[0] + self.e0)
        ri = 0.0 if self.area[0] > 0.9 * math.pi * RO**2 else RI
        rs = np.linspace(ri + 1e-4, RO - 1e-4, 4)
        tab = [[float(cf(self.mesh(r * math.cos(p), r * math.sin(p))))
                for p in np.radians(np.arange(0, 360, 30))] for r in rs]
        return dict(mean=jmean, rms=jrms, min=float(j.min()), max=float(j.max()),
                    rms_difference_to_ampere_J=float(math.sqrt(W @ (j - ja)**2)),
                    fourier_cos_sin=four, radii_m=rs.tolist(),
                    angles_deg=list(range(0, 360, 30)), J_A_per_m2=tab)

    def mean_bx(self, U, mat):
        self.gA.vec.FV().NumPy()[:] = U
        r = self.mesh.Materials(mat)
        return ng.Integrate(ng.grad(self.gA)[1], self.mesh, definedon=r, order=8) / \
            self.area[0 if mat == "shell" else 1]


def closed_form():
    """Permeable tube in a uniform field: mean wall field and field at the lead."""
    d = (MUR + 1)**2 * RO**2 - (MUR - 1)**2 * RI**2
    wall = BINF * 2 * MUR * (MUR + 1) * RO**2 / d
    dip = BINF * (MUR**2 - 1) * (RO**2 - RI**2) * RO**2 / d
    lead = BINF + dip / XL**2          # harmonic: disc mean = centre value
    return wall, lead, -V * LEN * (wall - lead)


def summarise(cs, runs):
    out = {}
    for (s, c), q in runs.items():
        h, T = np.array(q["hist"]), np.array(q["terms"])
        end = h[-1]
        late = h[h[:, 0] >= 25e-6]
        lab = ["minus_dBdt", "curl_v_x_B", "curl_J_over_sigma"]
        tt = T[:, 0]
        ter = {}
        for i, l in enumerate(lab):
            r, m = T[:, 1 + 2 * i], T[:, 2 + 2 * i]
            sel = tt >= 25e-6
            ter[l] = dict(
                rms_space_time=float(math.sqrt(np.trapezoid(r**2, tt) / (tt[-1] - tt[0]))),
                max_space_time=float(m.max()), t_of_max_s=float(tt[m.argmax()]),
                rms_25_to_50us=float(math.sqrt(np.mean(r[sel]**2))),
                max_25_to_50us=float(m[sel].max()),
                rms_end=float(r[-1]), max_end=float(m[-1]))
        pick = sorted({int(np.argmin(abs(h[:, 0] - x))) for x in
                       (1e-8, 1e-7, 3e-7, 1e-6, 3e-6, 1e-5, 2e-5, 3e-5, 4e-5, 5e-5)})
        d = dict(voltage_V=end[1], current_A=end[2], mean_J_over_sigma_times_L_V=end[3],
                 voltage_abs_max_25_to_50us_V=float(abs(late[:, 1]).max()),
                 mean_JL_abs_max_25_to_50us_V=float(abs(late[:, 3]).max()),
                 history_t_V_I_meanJL=h[pick].tolist(), terms_T_per_s=ter,
                 term_history_t_rms_max_x3=T[:: max(1, len(T) // 12)].tolist())
        if c == "open":
            d["current_density_end"] = cs.current_map(q["u"], q["k"], q["g"])
        out[f"{s}/{c}"] = d
    return out


CASES = {"device": (V, V, 0.0), "streaming": (V, 0.0, 0.0), "applied": (0.0, 0.0, -V * BINF),
         "slip1e-4": (V, 0.9999 * V, 0.0), "slip1e-3": (V, 0.999 * V, 0.0)}


def job(name, outfile):
    """name = kind[:option,...]; options h2 (half mesh), t2 (half step), r1 (far 1 m)"""
    ng.SetNumThreads(1)
    t0 = time.time()
    kind, _, opt = name.partition(":")
    opt = opt.split(",") if opt else []
    f = 0.5 if "h2" in opt else 1.0
    R = 1.0 if "r1" in opt else 2.0
    solid = kind.startswith("solid")
    mesh = make_mesh(0.6e-3 * f, 0.25e-3 * f, R, solid)
    ns = 80 if "t2" in opt else 40
    res = dict(job=name)
    if kind == "static":
        cs = Case(mesh, 0, 0, 0, r_out=R)
        cs.factor(cs.S.tocsr(), 0)
        U = cs.bnd(0).copy()
        U[cs.free] = cs.lu.solve(-cs.Pfd @ U[~cs.free])
        w, l, v = closed_form()
        res["out"] = dict(wall=cs.mean_bx(U, "shell"), wall_closed=w,
                          lead=cs.mean_bx(U, "lead"), lead_closed=l, voltage_closed=v)
    else:
        base = kind.replace("solid-", "").replace("-lowsigma", "").replace("-deform", "")
        vm, vg, e0 = CASES[base]
        deform = kind.endswith("deform")
        low = kind.endswith("lowsigma")
        cs = Case(mesh, vm, vg, e0, SIG_S / (1000 if low else 1), deform=deform,
                  r_out=R, solid=solid)
        if deform:
            ns = 16
        runs = cs.march(["uniform", "zero"], ["open"] if low or "slip" in base else list(RMS), nstep=ns)
        res["out"] = summarise(cs, runs)
        if "slip" in base:
            res["expected_voltage_V"] = (1 - vg / vm) * closed_form()[2]
        if base == "streaming":
            res["steady_crosscheck"] = {}
            for c in (["open"] if low else RMS):
                U, g, cur = cs.steady(RMS[c])
                res["steady_crosscheck"][c] = dict(
                    voltage_V=LEN * (g[0] - g[1]), current_A=cur,
                    mean_Bx_wall_T=cs.mean_bx(U, "shell"), mean_Bx_lead_T=cs.mean_bx(U, "lead"))
        res["steps"] = ns * 10
    res.update(dofs=cs.fes.ndof, elements=mesh.ne, shell_area_m2=cs.area[0],
               lead_area_m2=cs.area[1], seconds=time.time() - t0)
    json.dump(res, open(outfile, "w"), indent=1, default=float)


if __name__ == "__main__":
    job(sys.argv[1], sys.argv[2])
