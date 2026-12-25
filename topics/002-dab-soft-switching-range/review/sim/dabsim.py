"""Checker's switched circuit model of the dual active bridge for ngspice.

Written independently of the builder's model and of the aipe_electrical netlist
generator (only its gate-timing convention is adopted).

Topology (all node names lower case)::

    V1 p 0                        stiff port 1
    S1 p-a, S2 a-0, S3 p-b, S4 b-0          bridge 1 (v_ab = v(a) - v(b))
    a - Vil - Lser - Rsp - tp ; Lm tp-b ; ideal transformer (tp,b):(ts0,d) = n:1
    ts0 - Vis - ts - Rss - c
    S5 s-c, S6 c-0, S7 s-d, S8 d-0          bridge 2 (v_cd = v(c) - v(d))
    V2 s 0                        stiff port 2

Each switch k between drain D and source S consists of
  * a channel: behavioural conductance g_off + g_on * smoothstep(gate), with a
    0 V sense source (current drain -> source = i(vch_k));
  * an anti-parallel diode with a 0 V sense source (forward current source ->
    drain = i(vdi_k)); no junction capacitance, no transit time;
  * a charge-defined output capacitance Q(v) = C_inf v + Q_nl(v): the constant
    term is an ordinary linear capacitor; for the nonlinear part a B-source
    sets node q_k to SCALE * Q_nl(v_DS), a linear capacitor of 1/SCALE farad
    differentiates it and an F-source injects dQ_nl/dt between drain and
    source. The charge is a single-valued function of the voltage, so the
    element is charge-conserving by construction (verified by the
    single-device test).

Gate timing (convention of aipe_electrical gating): t = 0 is the centre of the
bridge-1 positive half-cycle (S1, S4 on). Ideal switching instants of bridge 1
are T/4 (falling) and 3T/4 (rising), of bridge 2 the same delayed by
t_phi = phi/360 * T. The outgoing pair is gated off dead/2 before and the
incoming pair is gated on dead/2 after the ideal instant. A gate edge is a
linear ramp of EDGE seconds centred on its nominal instant.
"""

from __future__ import annotations

import math
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np

SWITCH_NODES = {
    "s1": ("p", "a"), "s2": ("a", "0"), "s3": ("p", "b"), "s4": ("b", "0"),
    "s5": ("s", "c"), "s6": ("c", "0"), "s7": ("s", "d"), "s8": ("d", "0"),
}
POSITIVE_PAIR = {1: ("s1", "s4"), 2: ("s5", "s8")}   # on during the bridge's positive half-cycle
NEGATIVE_PAIR = {1: ("s2", "s3"), 2: ("s6", "s7")}
QSCALE = 1e9   # the charge node carries nanocoulombs as volts
QINT_C = 1e-6  # capacitance of the port charge integrators (1 V per microcoulomb)


@dataclass(frozen=True)
class Circuit:
    v1: float = 800.0
    v2: float = 400.0
    f_sw: float = 100e3
    phi_deg: float = 22.5
    n: float = 2.0
    l_series: float = 35e-6
    l_m: float | None = 5.18e-3
    r_series_p: float = 0.02
    r_series_s: float = 0.005
    dead_time: float = 200e-9
    edge: float = 2e-9
    r_on_p: float = 1e-3              # placeholder; with_devices() sets the database value
    r_on_s: float = 1e-3              # placeholder; with_devices() sets the database value
    r_off: float = 1e8
    coss_p: object | None = None     # devices.CossModel or None (no capacitance)
    coss_s: object | None = None
    diode_kind: str = "behavioural"   # "behavioural" (smooth B-source) or "spice" (ngspice D model)
    diode_vf: float = 0.8             # knee voltage of the behavioural diode (ideal-ish clamp; not a device value)
    diode_r: float = 0.02             # slope resistance above the knee
    diode_w: float = 0.05             # smoothing width of the knee in volts
    diode: str = "D(IS=1e-9 N=1.5 RS=0.02)"
    t_max: float = 1e-9
    t_print: float = 2e-8
    reltol: float = 1e-5
    abstol: float = 1e-7
    vntol: float = 1e-5
    chgtol: float = 1e-14
    method: str = "gear"
    options_extra: str = "maxord=2 trtol=1e6"

    @property
    def period(self) -> float:
        return 1.0 / self.f_sw

    @property
    def t_phi(self) -> float:
        return self.phi_deg / 360.0 * self.period

    def gate_on_instants(self, bridge: int) -> dict[str, float]:
        """Nominal gate turn-on instant in [0, T) of each switch of a bridge (centre of the ramp)."""
        T = self.period
        shift = 0.0 if bridge == 1 else self.t_phi
        out = {}
        for s in POSITIVE_PAIR[bridge]:
            out[s] = (3 * T / 4 + shift + self.dead_time / 2) % T
        for s in NEGATIVE_PAIR[bridge]:
            out[s] = (T / 4 + shift + self.dead_time / 2) % T
        return out

    def lossless_initial_currents(self) -> tuple[float, float]:
        """(i_L(0), i_m(0)) of the lossless ideal-switch model, used only as a starting guess."""
        T = self.period
        t = np.linspace(0, T, 200001)[:-1]
        sq = lambda x: np.where(((x / T + 0.25) % 1.0) < 0.5, 1.0, -1.0)  # +1 for -T/4 < x < T/4
        vab = self.v1 * sq(t)
        vcd = self.n * self.v2 * sq(t - self.t_phi)
        dt = T / len(t)
        il = np.cumsum(vab - vcd) * dt / self.l_series
        il0 = -(il.mean() - (vab - vcd)[0] * dt / self.l_series / 2)
        im0 = 0.0
        if self.l_m:
            im = np.cumsum(vcd) * dt / self.l_m
            im0 = -(im.mean() - vcd[0] * dt / self.l_m / 2)
        return float(il0), float(im0)


def _g(x: float) -> str:
    return f"{x:.12g}"


def switch_lines(c: "Circuit", k: str, d: str, s: str, ron: float, coss, v0: float) -> list[str]:
    """Channel, body diode and output capacitance of one switch between drain d and source s (gate node g_k)."""
    L: list[str] = []
    add = L.append
    add(f"Vch_{k} {d} ch_{k} DC 0")
    x = f"min(max(V(g_{k}),0),1)"
    add(f"Bch_{k} ch_{k} {s} I=V(ch_{k},{s})*({_g(1 / c.r_off)}+{_g(1 / ron)}*({x})*({x})*(3-2*({x})))")
    add(f"Vdi_{k} {s} di_{k} DC 0")
    if c.diode_kind == "spice":
        add(f"D_{k} di_{k} {d} dbody")
    else:
        # Smooth behavioural diode: i = G * w * ln(1 + exp((v - Vf) / w)), written in the overflow-safe form
        # max(x, 0) + w * ln(1 + exp(-|x| / w)). No charge storage (no reverse recovery).
        xx = f"(V(di_{k},{d})-{_g(c.diode_vf)})"
        add(f"Bd_{k} di_{k} {d} I={_g(1 / c.diode_r)}*(max({xx},0)"
            f"+{_g(c.diode_w)}*ln(1+exp(-abs({xx})/{_g(c.diode_w)})))")
    if coss is not None:
        add(f"Cinf_{k} {d} {s} {_g(coss.c_inf)} IC={_g(v0)}")
        if coss.c_a > 0 or coss.c_b > 0:
            add(f"Bq_{k} q_{k} 0 V={coss.spice_q_nonlinear_scaled(f'V({d},{s})', QSCALE)}")
            add(f"Cq_{k} q_{k} qs_{k} {_g(1 / QSCALE)} IC={_g(float(coss.q_nonlinear(v0)) * QSCALE)}")
            add(f"Vq_{k} qs_{k} 0 DC 0")
            add(f"Fq_{k} {d} {s} Vq_{k} 1")
    return L


def options_line(c: "Circuit") -> str:
    return (f".options method={c.method} {c.options_extra} reltol={_g(c.reltol)} abstol={_g(c.abstol)} "
            f"vntol={_g(c.vntol)} chgtol={_g(c.chgtol)}")


def build_netlist(c: Circuit, n_cycles: int, save_cycles: int, il0: float, im0: float, title: str = "") -> str:
    T, e = c.period, c.edge
    L: list[str] = []
    add = L.append
    add(f"* Checker's DAB circuit, {title}")
    add(f"* v1={c.v1:g} v2={c.v2:g} phi_deg={c.phi_deg:g} n={c.n:g} L={c.l_series:g} Lm={c.l_m} dead={c.dead_time:g}")
    add("* t=0: centre of bridge-1 positive half-cycle; phi>0: bridge-2 gates delayed, power port 1 -> port 2")
    add(f"V1 p 0 DC {_g(c.v1)}")
    add(f"V2 s 0 DC {_g(c.v2)}")
    # Drain-source voltage of the conducting switches at t = 0 (channel drop), so that the capacitor initial
    # conditions are consistent with the inductor initial currents and the first time step has no jump.
    i_sec0 = c.n * (il0 - (im0 if c.l_m else 0.0))
    von = {1: il0 * c.r_on_p, 2: -i_sec0 * c.r_on_s}
    for k, (d, s) in SWITCH_NODES.items():
        bridge = 1 if k in ("s1", "s2", "s3", "s4") else 2
        ron = c.r_on_p if bridge == 1 else c.r_on_s
        coss = c.coss_p if bridge == 1 else c.coss_s
        vbus = c.v1 if bridge == 1 else c.v2
        on_at_start = k in POSITIVE_PAIR[bridge]
        add(f"* ---- {k}: drain {d}, source {s}")
        v0 = von[bridge] if on_at_start else vbus - von[bridge]
        L.extend(switch_lines(c, k, d, s, ron, coss, v0))
        # gate
        t_on = c.gate_on_instants(bridge)[k]
        t_off = (t_on + T / 2 - c.dead_time) % T
        # PULSE sources put a breakpoint (hence a data point) at the start and the end of every gate ramp.
        if on_at_start:   # high at t = 0, low between t_off and t_on
            assert t_off < t_on, (k, t_off, t_on)
            add(f"Vg_{k} g_{k} 0 PULSE(1 0 {_g(t_off - e / 2)} {_g(e)} {_g(e)} {_g(t_on - t_off - e)} {_g(T)})")
        else:
            assert t_on < t_off, (k, t_on, t_off)
            add(f"Vg_{k} g_{k} 0 PULSE(0 1 {_g(t_on - e / 2)} {_g(e)} {_g(e)} {_g(t_off - t_on - e)} {_g(T)})")
    add("* ---- series path, magnetising inductance, ideal transformer")
    add("Vil a la DC 0")
    add(f"Lser la lb {_g(c.l_series)} IC={_g(il0)}")
    add(f"Rsp lb tp {_g(c.r_series_p)}")
    if c.l_m:
        add(f"Lm tp b {_g(c.l_m)} IC={_g(im0)}")
    add(f"Esec ts0 d tp b {_g(1 / c.n)}")
    add("Vis ts0 ts DC 0")
    add(f"Fpri tp b Vis {_g(1 / c.n)}")
    add(f"Rss ts c {_g(c.r_series_s)}")
    if c.diode_kind == "spice":
        add(f".model dbody {c.diode}")
    add(options_line(c))
    # Port charge integrators: the solver integrates the source currents with its own rule, so the charge is
    # consistent with the capacitor charges even where a current spike is not resolved by the output points.
    add(f"Fqp1 0 qp1 V1 1")
    add(f"Cqp1 qp1 0 {_g(QINT_C)} IC=0")
    add(f"Fqp2 0 qp2 V2 1")
    add(f"Cqp2 qp2 0 {_g(QINT_C)} IC=0")
    saves = ["v(a)", "v(b)", "v(c)", "v(d)", "i(Vil)", "i(Vis)", "v(qp1)", "v(qp2)"]
    if c.l_m:
        saves.append("i(Lm)")
    for k in SWITCH_NODES:
        saves += [f"i(Vch_{k})", f"i(Vdi_{k})"]
    add(".save " + " ".join(saves))
    t_stop = n_cycles * T
    t_start = (n_cycles - save_cycles) * T
    # TSTEP only sets the very first internal step (TSTEP / 10); TMAX is the step limit that matters.
    add(f".tran {_g(c.t_print)} {_g(t_stop)} {_g(t_start)} {_g(c.t_max)} uic")
    add(".end")
    return "\n".join(L) + "\n"


def ngspice_path() -> str | None:
    return shutil.which("ngspice")


def ngspice_version() -> str:
    out = subprocess.run([ngspice_path(), "--version"], capture_output=True, text=True).stdout
    for line in out.splitlines():
        if "ngspice-" in line:
            return line.strip("* ").strip()
    return out.strip()[:80]


def read_raw(path: Path) -> dict[str, np.ndarray]:
    """Read an ngspice binary rawfile (real data, one plot)."""
    data = path.read_bytes()
    head, _, body = data.partition(b"Binary:\n")
    lines = head.decode("ascii", errors="replace").splitlines()
    nvar = npts = 0
    names: list[str] = []
    in_vars = False
    for ln in lines:
        if ln.startswith("No. Variables:"):
            nvar = int(ln.split(":")[1])
        elif ln.startswith("No. Points:"):
            npts = int(ln.split(":")[1])
        elif ln.startswith("Variables:"):
            in_vars = True
        elif in_vars and ln.strip():
            names.append(ln.split()[1].lower())
    arr = np.frombuffer(body, dtype="<f8", count=nvar * npts).reshape(npts, nvar)
    return {name: arr[:, i].copy() for i, name in enumerate(names)}


def run_netlist(netlist: str, workdir: Path, name: str, timeout: float = 1800) -> tuple[dict[str, np.ndarray], str]:
    cir, raw, log = workdir / f"{name}.cir", workdir / f"{name}.raw", workdir / f"{name}.txt"
    cir.write_text(netlist)
    proc = subprocess.run([ngspice_path(), "-b", "-r", str(raw), "-o", str(log), str(cir)],
                          capture_output=True, text=True, timeout=timeout)
    logtext = log.read_text(errors="replace") if log.exists() else ""
    if proc.returncode != 0 or not raw.exists():
        raise RuntimeError(f"ngspice failed for {name}: rc={proc.returncode}\n{logtext[-2000:]}\n{proc.stderr[-2000:]}")
    return read_raw(raw), logtext


def _mean(t: np.ndarray, y: np.ndarray) -> float:
    return float(np.trapezoid(y, t) / (t[-1] - t[0]))


def _at(t: np.ndarray, y: np.ndarray, ts: float) -> float:
    return float(np.interp(ts, t, y))


def _window(w: dict, t0: float, t1: float) -> dict:
    """Slice of the waveforms on [t0, t1] with interpolated end points."""
    t = w["time"]
    i0, i1 = np.searchsorted(t, t0, "right"), np.searchsorted(t, t1, "left")
    out = {}
    for k, y in w.items():
        out[k] = np.concatenate(([np.interp(t0, t, y)], y[i0:i1], [np.interp(t1, t, y)]))
    return out


def vds(w: dict, k: str) -> np.ndarray:
    d, s = SWITCH_NODES[k]
    bus = {"p": None, "s": None}
    def node(nm):
        if nm == "0":
            return 0.0
        if nm in bus:
            return w[f"_v{nm}"]
        return w[f"v({nm})"]
    return node(d) - node(s)


def measure_cycle(c: Circuit, w: dict, cycle_start: float) -> dict:
    """Port powers and turn-on conditions for the period starting at cycle_start."""
    T = c.period
    w = dict(w)
    w["_vp"], w["_vs"] = np.full_like(w["time"], c.v1), np.full_like(w["time"], c.v2)
    cyc = _window(w, cycle_start, cycle_start + T)
    t = cyc["time"]
    out: dict = {
        # mean port power = bus voltage * charge through the source in one period / period
        "p1_W": -c.v1 * QINT_C * float(cyc["v(qp1)"][-1] - cyc["v(qp1)"][0]) / T,
        "p2_W": c.v2 * QINT_C * float(cyc["v(qp2)"][-1] - cyc["v(qp2)"][0]) / T,
        "mean_il_A": _mean(t, cyc["i(vil)"]),
        "mean_im_A": _mean(t, cyc["i(lm)"]) if "i(lm)" in cyc else 0.0,
        "il_rms_A": math.sqrt(_mean(t, cyc["i(vil)"] ** 2)),
        "transitions": [],
    }
    for bridge in (1, 2):
        on = c.gate_on_instants(bridge)
        for direction, incoming, outgoing in (("falling", NEGATIVE_PAIR[bridge], POSITIVE_PAIR[bridge]),
                                              ("rising", POSITIVE_PAIR[bridge], NEGATIVE_PAIR[bridge])):
            t_gate = on[incoming[0]]
            # Sampling instant: start of the gate ramp of the incoming devices (their channel conductance is
            # still exactly g_off there); the PULSE source places a breakpoint at this instant.
            ts = t_gate - c.edge / 2
            ts_abs = cycle_start + ((ts - cycle_start) % T)
            i_out = _at(w["time"], w["i(vil)"] if bridge == 1 else w["i(vis)"], ts_abs)
            rec = {
                "bridge": bridge, "direction": direction, "t_sample_in_period_s": ts % T,
                "bridge_current_A": i_out,
                "bridge_current_primary_referred_A": i_out if bridge == 1 else i_out / c.n,
                "incoming": {}, "outgoing_diode_A": {}, "incoming_diode_A": {},
            }
            for k in incoming:
                rec["incoming"][k] = {"vds_at_turn_on_V": _at(w["time"], vds(w, k), ts_abs)}
                rec["incoming_diode_A"][k] = _at(w["time"], w[f"i(vdi_{k})"], ts_abs)
            for k in outgoing:
                rec["outgoing_diode_A"][k] = _at(w["time"], w[f"i(vdi_{k})"], ts_abs)
            rec["outgoing_diodes_conducting"] = bool(max(rec["outgoing_diode_A"].values()) > 0.05)
            rec["incoming_diodes_conducting"] = bool(max(rec["incoming_diode_A"].values()) > 0.05)
            rec["max_vds_at_turn_on_V"] = max(d["vds_at_turn_on_V"] for d in rec["incoming"].values())
            out["transitions"].append(rec)
    for bridge in (1, 2):
        out[f"vds_on_max_b{bridge}_V"] = max(tr["max_vds_at_turn_on_V"] for tr in out["transitions"]
                                             if tr["bridge"] == bridge)
    return out


@dataclass
class SteadyState:
    last: dict
    previous: dict
    stages: list = field(default_factory=list)
    converged: bool = False
    log_tail: str = ""
    netlist: str = ""
    waveforms: dict | None = None
    end_state: tuple = (0.0, 0.0)


def run_steady_state(c: Circuit, name: str, workdir: Path | None = None, first_cycles: int = 14,
                     next_cycles: int = 8, max_stages: int = 6, tol_mean_a: float = 2e-3,
                     tol_vds_frac: float = 2e-3, keep_waveforms: bool = False,
                     start: tuple[float, float] | None = None) -> SteadyState:
    """Reach the periodic steady state by repeated transient runs.

    Each stage is a transient of several periods started from inductor currents (i_L, i_m) at a period
    boundary (t = 0 mod T, where all capacitor states are fixed by the switch states). After a stage the
    period mean of each current over the last period, which is zero in the half-wave-symmetric steady state
    and otherwise decays only with L/R, is subtracted from the end state to start the next stage. Stops when
    the period means are below tol_mean_a and the turn-on voltages changed by less than tol_vds_frac of
    the bus voltage between the last two periods.
    """
    tmp = None
    if workdir is None:
        tmp = tempfile.TemporaryDirectory(prefix="dabsim_")
        workdir = Path(tmp.name)
    il0, im0 = start if start is not None else c.lossless_initial_currents()
    T = c.period
    result = None
    stages = []
    try:
        for stage in range(max_stages):
            ncyc = first_cycles if stage == 0 else next_cycles
            # ngspice occasionally aborts with "timestep too small" after a breakpoint (see notes.md); the
            # stage is then repeated with another linear solver or a marginally different step limit. The
            # variant used is recorded with the stage.
            variants = [("as specified", c),
                        ("klu solver", replace(c, options_extra=c.options_extra + " klu")),
                        ("t_max * 0.97", replace(c, t_max=c.t_max * 0.97)),
                        ("t_max * 0.97, klu solver", replace(c, t_max=c.t_max * 0.97,
                                                             options_extra=c.options_extra + " klu"))]
            error = None
            for variant, cv in variants:
                net = build_netlist(cv, ncyc, 2, il0, im0, title=f"{name} stage {stage}")
                try:
                    w, log = run_netlist(net, workdir, f"{name}_st{stage}")
                    break
                except RuntimeError as exc:
                    error = exc
            else:
                raise error
            t_end = ncyc * T
            last = measure_cycle(c, w, t_end - T)
            prev = measure_cycle(c, w, t_end - 2 * T)
            dv = [abs(a["max_vds_at_turn_on_V"] - b["max_vds_at_turn_on_V"]) / (c.v1 if a["bridge"] == 1 else c.v2)
                  for a, b in zip(last["transitions"], prev["transitions"])]
            info = {
                "stage": stage, "cycles": ncyc, "solver_variant": variant, "il0_A": il0, "im0_A": im0,
                "mean_il_last_A": last["mean_il_A"], "mean_im_last_A": last["mean_im_A"],
                "max_vds_change_cycle_to_cycle_frac_of_bus": max(dv),
                "p2_change_cycle_to_cycle_W": last["p2_W"] - prev["p2_W"],
                "points_last_two_cycles": int(len(w["time"])),
            }
            stages.append(info)
            ok = (abs(last["mean_il_A"]) < tol_mean_a and abs(last["mean_im_A"]) < tol_mean_a
                  and max(dv) < tol_vds_frac)
            result = SteadyState(last=last, previous=prev, stages=stages, converged=ok,
                                 log_tail=log[-1500:], netlist=net, waveforms=w if keep_waveforms else None)
            il0 = float(w["i(vil)"][-1]) - last["mean_il_A"]
            im0 = (float(w["i(lm)"][-1]) - last["mean_im_A"]) if "i(lm)" in w else 0.0
            result.end_state = (il0, im0)
            if ok:
                break
    finally:
        if tmp is not None:
            tmp.cleanup()
    return result


def with_devices(c: Circuit, scalars: dict, models: dict) -> Circuit:
    return replace(c, r_on_p=scalars["primary"].rds_on_ohm, r_on_s=scalars["secondary"].rds_on_ohm,
                   coss_p=models["primary"], coss_s=models["secondary"])
