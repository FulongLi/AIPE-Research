"""Criterion C: the dual active bridge under single phase shift with dead time and
voltage-dependent output capacitance, solved in time for the periodic steady state.

Everything is referred to the primary (bridge-1) side. States: series-inductor current i
(positive from bridge 1 to bridge 2), magnetising current im, bridge voltages u1 and u2 (u2 is
the primary-referred voltage of bridge 2). In single phase shift both legs of a bridge commutate
together and symmetrically, so one state per bridge is enough: with all four devices of a bridge
off, C_leg(va) dva/dt = -i_out for leg a, va = (u + V)/2 and C_leg(va) = C(va) + C(V - va) + C_node.

Gate timing (the convention of ``aipe_electrical`` gating): the ideal rising edge of bridge 1 is
at t = 0, that of bridge 2 at t_phi; the outgoing devices are gated off td/2 before and the
incoming devices gated on td/2 after the ideal instant. Body diodes clamp the bridge voltage at
the rails (ideal diodes, no forward drop).

Left out: every loss during the interval, channel dynamics, gate-drain capacitance apart from
C_oss, loop and common-source inductance, reverse recovery, winding capacitance (C_node is a
lumped stand-in), temperature.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np
from scipy.integrate import solve_ivp

from devices import Cap


@dataclass(frozen=True)
class Bridge:
    vbus: float            # its own DC voltage, V
    n: float               # referral factor to the primary: 1 for bridge 1, Np/Ns for bridge 2
    cap: Cap               # one device
    c_node: float = 0.0    # added linear capacitance per switching node (own side), F

    @property
    def vref(self) -> float:
        return self.n * self.vbus

    def c_leg_ref(self, u: float) -> float:
        """Leg capacitance referred to the primary at referred bridge voltage u."""
        va = 0.5 * (u / self.n + self.vbus)
        va = min(max(va, 0.0), self.vbus)
        return float(self.cap.c(va) + self.cap.c(self.vbus - va) + self.c_node) / self.n**2

    def turn_on_energy_leg(self, v_res: float) -> float:
        """Energy dissipated in one leg when a device is gated on at drain-source voltage v_res.

        Charge and energy balance: the incoming device loses E(v_res); the opposite device is
        charged from V - v_res to V through the channel from the bus.
        """
        v, c = self.vbus, self.cap
        v_res = min(max(v_res, 0.0), v)
        return float(c.e(v_res) + v * (c.q(v) - c.q(v - v_res)) - (c.e(v) - c.e(v - v_res))
                     + 0.5 * self.c_node * v_res**2)


@dataclass(frozen=True)
class Converter:
    b1: Bridge
    b2: Bridge
    f_sw: float
    l_series: float                 # total, primary-referred, H
    l_mag: float | None = None      # primary-referred, H
    l_mag_side: int = 2             # 2: on the bridge-2 side of the series inductance; 1: bridge-1 side
    dead_time: float = 200e-9

    def with_(self, **kw) -> "Converter":
        return replace(self, **kw)


@dataclass
class Transition:
    v_res: float          # drain-source voltage of the incoming devices at gate turn-on, own side, V
    i_out: float          # bridge current at gate turn-on in the direction that discharges the incoming devices, own side, A
    diode_conducting: bool  # body diodes of the outgoing devices conducting at gate turn-on
    t_complete: float | None  # time from gate turn-off to reaching the opposite rail, s
    e_leg: float          # energy dissipated per leg at this turn-on, J


@dataclass
class Solution:
    phi_cmd_rad: float
    converged: bool
    iterations: int
    p_link: float          # power through the link, mean of u1*i1, W
    p_link2: float         # same at bridge 2, mean of u2*i2, W (equal to p_link when periodic)
    tr1: Transition
    tr2: Transition
    p_hard1: float         # hard-switching dissipation of bridge 1, W
    p_hard2: float
    i_rms: float           # series current RMS, A
    i0: float
    im0: float
    wave: dict = field(default_factory=dict)


_FIXED_N, _FIXED_P, _DEAD = 0, 1, 2


def _half_cycle(cv: Converter, phi_cmd: float, i0: float, im0: float, rtol: float, record: bool = False):
    """Integrate one half period starting just before the first gate turn-off."""
    T = 1.0 / cv.f_sw
    td = cv.dead_time
    tphi = phi_cmd / (2.0 * math.pi) * T
    L = cv.l_series
    lm = cv.l_mag
    V = (cv.b1.vref, cv.b2.vref)
    bridges = (cv.b1, cv.b2)
    events = sorted([(-td / 2, 0, "off"), (td / 2, 0, "on"), (tphi - td / 2, 1, "off"), (tphi + td / 2, 1, "on")])
    t = events[0][0]
    t_end = t + T / 2
    events.append((t_end, -1, "end"))
    mode = [_FIXED_N, _FIXED_N]
    clamp = [0, 0]                 # in dead mode: -1 clamped low, +1 clamped high, 0 free
    y = np.array([i0, im0, -V[0], -V[1], 0.0, 0.0, 0.0])   # i, im, u1, u2, W1, W2, int i^2
    t_off = [None, None]
    t_done = [None, None]
    trans = [None, None]
    rec_t, rec_y = [], []

    def currents(yy):
        i, im = yy[0], yy[1]
        if lm is None:
            return i, i
        return (i + im, i) if cv.l_mag_side == 1 else (i, i - im)

    def drive(yy, b):
        """Positive when the bridge current raises the bridge voltage."""
        i1, i2 = currents(yy)
        return -i1 if b == 0 else i2

    def rhs(_t, yy):
        i1, i2 = currents(yy)
        u1, u2 = yy[2], yy[3]
        d = np.zeros(7)
        d[0] = (u1 - u2) / L
        if lm is not None:
            d[1] = (u1 if cv.l_mag_side == 1 else u2) / lm
        if mode[0] == _DEAD and clamp[0] == 0:
            d[2] = -2.0 * i1 / bridges[0].c_leg_ref(u1)
        if mode[1] == _DEAD and clamp[1] == 0:
            d[3] = 2.0 * i2 / bridges[1].c_leg_ref(u2)
        d[4] = u1 * i1
        d[5] = u2 * i2
        d[6] = yy[0] ** 2
        return d

    def set_clamp(b):
        """Decide free or clamped for a dead bridge sitting at a rail."""
        u = y[2 + b]
        g = drive(y, b)
        if u >= V[b] * (1 - 1e-12) and g >= 0:
            clamp[b], y[2 + b] = 1, V[b]
        elif u <= -V[b] * (1 - 1e-12) and g <= 0:
            clamp[b], y[2 + b] = -1, -V[b]
        else:
            clamp[b] = 0

    for t_next, b_ev, kind in events:
        # advance from t to t_next
        while t < t_next - 1e-18:
            if mode[0] != _DEAD and mode[1] != _DEAD:
                dt = t_next - t
                u1, u2 = y[2], y[3]
                di = (u1 - u2) / L * dt
                dim = 0.0 if lm is None else (u1 if cv.l_mag_side == 1 else u2) / lm * dt
                ia, ima = y[0], y[1]
                ib, imb = ia + di, ima + dim
                if lm is None:
                    i1a = i2a = ia; i1b = i2b = ib
                elif cv.l_mag_side == 1:
                    i1a, i1b, i2a, i2b = ia + ima, ib + imb, ia, ib
                else:
                    i1a, i1b, i2a, i2b = ia, ib, ia - ima, ib - imb
                y[4] += u1 * 0.5 * (i1a + i1b) * dt
                y[5] += u2 * 0.5 * (i2a + i2b) * dt
                y[6] += (ia * ia + ia * ib + ib * ib) / 3.0 * dt
                y[0], y[1] = ib, imb
                if record:
                    rec_t += [t, t_next]; rec_y += [np.r_[ia, ima, u1, u2], np.r_[ib, imb, u1, u2]]
                t = t_next
                break
            evs, tags = [], []
            for b in (0, 1):
                if mode[b] != _DEAD:
                    continue
                if clamp[b] == 0:
                    hi = (lambda _t, yy, b=b: yy[2 + b] - V[b] * (1 + 1e-9)); hi.terminal, hi.direction = True, 1
                    lo = (lambda _t, yy, b=b: yy[2 + b] + V[b] * (1 + 1e-9)); lo.terminal, lo.direction = True, -1
                    evs += [hi, lo]; tags += [(b, 1), (b, -1)]
                else:
                    rel = (lambda _t, yy, b=b: drive(yy, b)); rel.terminal = True
                    rel.direction = -clamp[b]   # clamped high releases when the drive turns negative
                    evs.append(rel); tags.append((b, 0))
            sol = solve_ivp(rhs, (t, t_next), y, method="RK45", rtol=rtol, atol=1e-12, events=evs,
                            max_step=(t_next - t) / 20 if record else np.inf, first_step=min(1e-10, (t_next - t) / 4))
            if record:
                rec_t += list(sol.t); rec_y += [c[:4].copy() for c in sol.y.T]
            y = sol.y[:, -1].copy()
            t = sol.t[-1]
            for (b, what), te in zip(tags, sol.t_events):
                if len(te) == 0:
                    continue
                if what == 0:
                    clamp[b] = 0                       # diode stops conducting
                else:
                    clamp[b], y[2 + b] = what, what * V[b]   # reached a rail: diode clamps
                    if what == 1 and t_done[b] is None:
                        t_done[b] = t - t_off[b]
        t = t_next
        if kind == "off":
            mode[b_ev] = _DEAD
            t_off[b_ev] = t
            set_clamp(b_ev)
        elif kind == "on":
            br = bridges[b_ev]
            u = y[2 + b_ev]
            v_res = 0.5 * (V[b_ev] - u) / br.n
            g = drive(y, b_ev)
            diode = clamp[b_ev] == -1 and g < 0
            trans[b_ev] = Transition(
                v_res=max(v_res, 0.0), i_out=g * br.n, diode_conducting=bool(diode),
                t_complete=t_done[b_ev], e_leg=br.turn_on_energy_leg(v_res))
            y[2 + b_ev] = V[b_ev]
            mode[b_ev], clamp[b_ev] = _FIXED_P, 0
    wave = {}
    if record:
        arr = np.array(rec_y)
        wave = {"t": np.array(rec_t), "i": arr[:, 0], "im": arr[:, 1], "u1": arr[:, 2], "u2": arr[:, 3]}
    return y, trans, wave


def solve(cv: Converter, phi_cmd: float, rtol: float = 1e-9, record: bool = False, guess=None) -> Solution:
    """Periodic steady state at a commanded phase shift (rad)."""
    T = 1.0 / cv.f_sw
    i0, im0 = guess if guess is not None else (0.0, 0.0)
    converged, it = False, 0
    for it in range(1, 80):
        y, trans, _ = _half_cycle(cv, phi_cmd, i0, im0, rtol)
        ei, em = y[0] + i0, y[1] + im0     # half-wave antisymmetry: x(T/2) = -x(0)
        if abs(ei) < 1e-7 and abs(em) < 1e-7:
            converged = True
            break
        i0, im0 = i0 - 0.5 * ei, im0 - 0.5 * em
    y, trans, wave = _half_cycle(cv, phi_cmd, i0, im0, rtol, record=record)
    return Solution(
        phi_cmd_rad=phi_cmd, converged=converged, iterations=it,
        p_link=2.0 * y[4] / T, p_link2=2.0 * y[5] / T, tr1=trans[0], tr2=trans[1],
        p_hard1=4.0 * cv.f_sw * trans[0].e_leg, p_hard2=4.0 * cv.f_sw * trans[1].e_leg,
        i_rms=math.sqrt(2.0 * y[6] / T), i0=i0, im0=im0, wave=wave)
