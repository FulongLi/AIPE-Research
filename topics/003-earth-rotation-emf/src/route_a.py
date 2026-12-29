"""Route A of Q1: shell (or solid cylinder), return lead and meter circuit in a uniform field.

Magnetoquasistatics with Ohm's law for moving matter, in the inertial frame K where the far
field is steady. A_z in the wall is expanded in harmonics round the axis and polynomials across
the wall; bore and outside are exact harmonic series. Coordinates move with the geometry (v_g);
the material moves with v_m. The current is an unknown; no steady state is assumed.
Voltage is positive when it drives current through the shell along +z.
"""
import numpy as np
from numpy.polynomial import legendre as leg
from scipy.linalg import lu_factor, lu_solve

MU0 = 1.257e-6
NOM = dict(mu_r=9500.0, sigma=2.07, a=0.0061, b=0.010, B=45e-6, v=354.0, L=0.279,
           d=0.020, r_l=0.001, sigma_l=1e5)
# Radau IIA, three stages, order five
S6 = np.sqrt(6)
RA = np.array([[(88 - 7 * S6) / 360, (296 - 169 * S6) / 1800, (-2 + 3 * S6) / 225],
               [(296 + 169 * S6) / 1800, (88 + 7 * S6) / 360, (-2 - 3 * S6) / 225],
               [(16 - S6) / 36, (16 + S6) / 36, 1 / 9]])
RC = np.array([(4 - S6) / 10, (4 + S6) / 10, 1.0])


class Section:
    def __init__(self, nh=8, nr=8, vm=1.0, vg=1.0, Rm=np.inf, E_applied=0.0, **kw):
        """vm, vg in units of v; Rm in ohm (inf = open); E_applied in V/m, along z, on both conductors."""
        self.p = p = {**NOM, **kw}
        self.vm, self.vg, self.Rm, self.Ea = vm * p["v"], vg * p["v"], Rm, E_applied
        a, b = p["a"], p["b"]
        mu, sg = p["mu_r"] * MU0, p["sigma"]
        self.harm = [(0, 0)] + [(n, k) for n in range(1, nh + 1) for k in (0, 1)]   # k: 0 cos, 1 sin
        q, nphi = nr + nh + 6, 4 * nh + 16
        x, w = leg.leggauss(q)
        self.rho, self.phi = 0.5 * (b - a) * x + 0.5 * (b + a), 2 * np.pi * np.arange(nphi) / nphi
        self.W = np.outer(0.5 * (b - a) * w * self.rho, np.full(nphi, 2 * np.pi / nphi)).ravel()
        self.area = self.W.sum()

        def radial(n, r):
            """Values and slopes of the radial functions of harmonic n."""
            if a > 0:
                t = (2 * r - a - b) / (b - a)
                c = np.eye(nr)
                return leg.legval(t, c).T, leg.legval(t, leg.legder(c)).T * 2 / (b - a)
            s = r / b                                                   # solid: s^n * P_j(2 s^2 - 1)
            t, c = 2 * s * s - 1, np.eye(nr)
            P, dP = leg.legval(t, c).T, leg.legval(t, leg.legder(c)).T * 4 * s[:, None]
            sn = s[:, None] ** n
            dsn = n * s[:, None] ** max(n - 1, 0) if n else 0 * sn
            return sn * P, (dsn * P + sn * dP) / b

        V, Dr, Dp, at_b, at_a = [], [], [], [], []
        for n, k in self.harm:
            f, df = radial(n, self.rho)
            c = np.cos(n * self.phi) if k == 0 else np.sin(n * self.phi)
            dc = -n * np.sin(n * self.phi) if k == 0 else n * np.cos(n * self.phi)
            V.append(np.einsum("ij,k->ikj", f, c)); Dr.append(np.einsum("ij,k->ikj", df, c))
            Dp.append(np.einsum("ij,k->ikj", f / self.rho[:, None], dc))
            at_b.append(radial(n, np.array([b]))[0][0]); at_a.append(radial(n, np.array([a]))[0][0])
        stack = lambda L: np.concatenate(L, axis=2).reshape(q * nphi, -1)
        self.V, Dr, Dp = stack(V), stack(Dr), stack(Dp)
        ph = np.tile(self.phi, q)
        self.Dy = np.sin(ph)[:, None] * Dr + np.cos(ph)[:, None] * Dp
        self.y = np.repeat(self.rho, nphi) * np.sin(ph)
        nA = self.V.shape[1]
        self.nA, iI, iS, iL = nA, nA, nA + 1, nA + 2                    # A, I_shell, g_shell, g_lead
        N = nA + 3
        M, K = np.zeros((N, N)), np.zeros((N, N))
        f0, f1 = np.zeros(N), np.zeros(N)                                # M x' + K x = f0 + f1 t
        WV = self.W[:, None] * self.V
        wrel = self.vm - self.vg
        M[:nA, :nA] = sg * WV.T @ self.V
        K[:nA, :nA] = (Dr.T @ (self.W[:, None] * Dr) + Dp.T @ (self.W[:, None] * Dp)) / mu + sg * wrel * WV.T @ self.Dy
        K[:nA, iS] = -sg * WV.sum(0)
        f0[:nA] = sg * self.Ea * WV.sum(0)
        d, B = p["d"], p["B"]
        cI = MU0 / (2 * np.pi)
        lead, lead_dy = np.zeros(N), np.zeros(N)                         # mean A and dA/dy at the lead
        lead_dy0 = B
        for h, (n, k) in enumerate(self.harm):
            s = slice(h * nr, (h + 1) * nr)
            ang = 2 * np.pi if n == 0 else np.pi
            if n == 0:
                K[s, iI] += at_b[h]                                      # flux at rho = b carries I
                self.b0 = (s, at_b[h])
                continue
            K[s, s] += ang * n / MU0 * np.outer(at_b[h], at_b[h])
            if a > 0:
                K[s, s] += ang * n / MU0 * np.outer(at_a[h], at_a[h])
            q_n = (b / d) ** n * (-1) ** n
            if k == 1:
                U = B * b if n == 1 else 0.0
                f0[s] += 2 * ang * n / MU0 * U * at_b[h]
                lead_dy[s] += -n / d * q_n * at_b[h]; lead_dy0 += n / d * q_n * U
            else:
                U = -cI / n * q_n                                        # per ampere of shell current
                K[s, iI] -= 2 * ang * n / MU0 * U * at_b[h]
                lead[s] += q_n * at_b[h]; lead[iI] -= q_n * U
        s, v = self.b0
        K[iI, s] = v; K[iI, iI] = -cI * np.log(d / b); f1[iI] = B * self.vg
        lead[iI] += cI * (np.log(p["r_l"]) - 0.25) - cI * np.log(d)
        # lead: g_l + E - dA/dt - w dA/dy = -I / (sigma S)
        Rl = 1 / (p["sigma_l"] * np.pi * p["r_l"] ** 2)
        M[iL] = lead; K[iL] = wrel * lead_dy; K[iL, iL] = -1; K[iL, iI] -= Rl
        f0[iL] = self.Ea - B * self.vg - wrel * lead_dy0
        if np.isinf(Rm):
            K[iS, iI] = 1
        else:
            K[iS, iL], K[iS, iS], K[iS, iI] = p["L"], -p["L"], -Rm
        self.M, self.K, self.f0, self.f1 = M, K, f0, f1

    def scales(self):
        """Row and column scaling: the unknowns span many powers of ten."""
        c = np.concatenate([np.full(self.nA, self.p["B"] * self.p["b"]), [1e-6, 1e-2, 1e-2]])
        r = 1 / np.abs(self.K * c + 1e6 * self.M * c).max(1)
        return r, c

    def start(self, kind):
        x = np.zeros(self.nA + 3)
        if kind == "undisturbed":
            G = self.V.T @ (self.W[:, None] * self.V)
            x[:self.nA] = np.linalg.solve(G, self.V.T @ (self.W * self.p["B"] * self.y))
        return x

    def run(self, T, steps, kind="undisturbed", keep=20):
        h, N = T / steps, self.nA + 3
        r, c = self.scales()
        M, K = r[:, None] * self.M * c, r[:, None] * self.K * c
        lu = lu_factor(np.kron(np.eye(3), M) + h * np.kron(RA, K))
        x, out, last = self.start(kind) / c, [], None
        for n in range(steps):
            t = (n + RC) * h
            F = r[None] * (self.f0[None] + self.f1[None] * t[:, None]) - (K @ x)[None]
            k = lu_solve(lu, F.ravel()).reshape(3, N)                    # stage slopes
            # algebraic rows are met at the last stage (stiffly accurate)
            x = x + h * (RA[2] @ k)
            last = k[2]
            if (n + 1) % max(1, steps // keep) == 0:
                out.append(self.report((n + 1) * h, x * c, last * c))
        return x * c, last * c, out

    def steady(self):
        """Long-time state for v_g = 0 or v = 0, where the far field does not change in these axes."""
        assert self.vg == 0
        r, c = self.scales()
        x = np.linalg.solve(r[:, None] * self.K * c, r * self.f0) * c
        return x, 0 * x

    def grad(self, f):
        f = f.reshape(len(self.rho), len(self.phi))
        x = self.rho; w = np.array([1 / np.prod((x[i] - np.delete(x, i)) / (x[-1] - x[0])) for i in range(len(x))])
        D = np.where(np.eye(len(x)) == 1, 0, (w[None] / w[:, None]) / np.where(np.eye(len(x)) == 1, 1, x[:, None] - x[None]))
        D -= np.diag(D.sum(1))
        m = np.fft.fftfreq(len(self.phi), 1 / len(self.phi)) * 1j
        fr, fp = D @ f, np.fft.ifft(m * np.fft.fft(f, axis=1), axis=1).real / x[:, None]
        c, s = np.cos(self.phi), np.sin(self.phi)
        return (fr * c - fp * s).ravel(), (fr * s + fp * c).ravel()

    def report(self, t, x, xd):
        A, Ad = x[:self.nA], xd[:self.nA]
        I, gs, gl = x[self.nA:]
        dy = self.Dy @ A
        J_s = gs + self.Ea - self.V @ Ad - (self.vm - self.vg) * dy       # J / sigma
        rms = lambda u, v: float(np.sqrt(np.sum(self.W * (u * u + v * v)) / self.area))
        mx = lambda u, v: float(np.sqrt((u * u + v * v).max()))
        terms = {"minus_dB_dt": self.V @ Ad - self.vg * dy, "curl_v_x_B": self.vm * dy, "diffusion": J_s}
        out = {"t_us": t * 1e6, "current_A": float(I), "voltage_shell_lead_V": float((gl - gs) * self.p["L"]),
               "volume_average_emf_V": float(np.sum(self.W * J_s) / self.area * self.p["L"]),
               "J_over_sigma_rms_V_per_m": rms(J_s, 0 * J_s), "J_over_sigma_max_V_per_m": mx(J_s, 0 * J_s),
               "mean_Bx_T": float(np.sum(self.W * dy) / self.area)}
        for k, f in terms.items():
            g = self.grad(f)
            out[k + "_rms_T_per_s"], out[k + "_max_T_per_s"] = rms(*g), mx(*g)
        return out
