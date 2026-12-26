"""Figures of topic 002, drawn only from files in results/ (and review/results/ for the circuit data).

AIPE figure style: light background, series colours in the fixed order, text never in a series
colour, the title states the finding, the caption says what kind of result it is.
"""

from __future__ import annotations

import csv
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from devices import RESULTS, TOPIC

FIG = TOPIC / "figures"
C1, C2, C3, C4 = "#1f6f9c", "#c8641e", "#2e9463", "#8a5fb5"
TEXT = "#222222"
plt.rcParams.update({
    "figure.facecolor": "#fbfbf9", "axes.facecolor": "#fbfbf9", "savefig.facecolor": "#fbfbf9",
    "text.color": TEXT, "axes.labelcolor": TEXT, "xtick.color": TEXT, "ytick.color": TEXT,
    "axes.edgecolor": "#888888", "axes.grid": True, "grid.color": "#dddddd", "grid.linewidth": 0.6,
    "font.size": 9, "axes.titlesize": 9.5, "figure.titlesize": 11, "legend.frameon": False,
})


def _csv(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def _f(x):
    return float("inf") if x in ("inf", "", "None") else float(x)


def _caption(fig, text):
    fig.text(0.01, 0.005, text, ha="left", va="bottom", fontsize=7.5, color="#555555", wrap=True)


def fig_map():
    rows = _csv(RESULTS / "plane_baseline.csv")
    v2s = sorted({float(r["v2"]) for r in rows})
    powers = np.arange(100.0, 10001.0, 100.0)
    bnd = _csv(RESULTS / "boundaries.csv")
    frac = json.loads((RESULTS / "plane_fraction.json").read_text())["all_eight_soft_percent"]
    b400 = next(b for b in bnd if float(b["v2_V"]) == 400.0)
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.6), sharey=True)
    for ax, (bridge, bus_of, name) in zip(axes, ((1, lambda v: 800.0, "800 V bridge (leads)"),
                                                 (2, lambda v: v, "400 V bridge (lags)"))):
        z = np.zeros((len(v2s), len(powers)))
        for k, v2 in enumerate(v2s):
            rr = [r for r in rows if float(r["v2"]) == v2]
            p = np.array([float(r["p_link"]) for r in rr])
            f = np.array([float(r[f"vres{bridge}"]) for r in rr]) / bus_of(v2)
            sel = p >= -50
            pm = np.maximum.accumulate(p[sel]); keep = np.r_[True, np.diff(pm) > 1e-6]
            z[k] = np.interp(powers, pm[keep], f[sel][keep])
        im = ax.pcolormesh(powers / 1e3, v2s, z, cmap="Greys", vmin=0, vmax=1.6, shading="nearest", rasterized=True)
        for key, col, ls, lab in ((f"A_bridge{bridge}_W", C1, "--", "A: current direction (the tool)"),
                                  (f"B1_bridge{bridge}_W", C2, ":", "B1: inductor energy against 4 E_oss"),
                                  (f"B2_bridge{bridge}_W", C3, "-.", "B2: inductor energy against charge work"),
                                  (f"C_bridge{bridge}_W", C4, "-", "C: charge within the dead time, solved")):
            x = np.array([min(_f(b[key]), 10500.0) for b in bnd]) / 1e3
            ax.plot(x, [float(b["v2_V"]) for b in bnd], color=col, ls=ls, lw=2.4 if ls == "-" else 1.8, label=lab)
        ax.set_xlim(0.1, 10); ax.set_ylim(350, 450)
        ax.set_xlabel("port power, kW")
        ax.set_title(f"{name}: soft-switched to the right of each line", color=TEXT)
    axes[0].set_ylabel("port-2 voltage, V")
    axes[0].legend(loc="lower right", fontsize=7.5, facecolor="#fbfbf9", framealpha=0.9, frameon=True, edgecolor="#cccccc")
    cb = fig.colorbar(im, ax=axes, fraction=0.025, pad=0.02, ticks=[0, 0.5, 1.0])
    cb.set_label("drain voltage at turn-on / bus voltage (C)")
    cb.ax.set_ylim(0, 1)
    fig.suptitle(f"With the 200 ns dead time the leading bridge hard-switches below {float(b400['C_bridge1_W'])/1e3:.1f} kW at 400 V;\n"
                 f"all eight switches are soft over {frac['C']:.0f} % of the plane, not the {frac['A']:.0f} % the current-direction rule gives",
                 color=TEXT, fontsize=10, x=0.01, ha="left")
    _caption(fig, "Model result (analysis with a time-domain solution of the dead-time interval; device capacitance law fitted to four "
                  "datasheet scalars per device). Power flow port 1 to port 2, 800 V port 1, 100 kHz. Not a measurement.")
    fig.subplots_adjust(left=0.07, right=0.9, top=0.8, bottom=0.17, wspace=0.06)
    fig.savefig(FIG / "fig1_soft_switching_map.png", dpi=170)
    plt.close(fig)


def fig_dead_time():
    sens = {r["name"]: r for r in _csv(RESULTS / "sensitivities.csv")}
    tds = [50, 75, 100, 125, 150, 200, 300, 400]
    get = lambda td, key: _f(sens["baseline" if td == 200 else f"dead_time_ns={td}"][key])
    wav = json.loads((RESULTS / "waveform_examples.json").read_text())["phi_cmd_deg"]
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.3))
    ax = axes[0]
    for key, col, lab, mk in (("boundary1_350V_W", C1, "350 V", "o"), ("boundary1_400V_W", C2, "400 V", "s"), ("boundary1_450V_W", C3, "450 V", "^")):
        ax.plot(tds, [min(get(t, key), 10000) / 1e3 for t in tds], color=col, marker=mk, ms=4, label=f"800 V bridge, port 2 at {lab}")
    ax.plot(tds, [min(get(t, "boundary2_400V_W"), 10000) / 1e3 for t in tds], color=C4, marker="D", ms=4, ls="--", label="400 V bridge, port 2 at 400 V")
    ax.set_xlabel("dead time, ns"); ax.set_ylabel("lowest soft-switched power, kW"); ax.set_ylim(0, 10.3)
    ax.set_title("Boundary power against dead time (criterion C)", color=TEXT)
    ax.legend(fontsize=7.5, loc="center right", facecolor="#fbfbf9", framealpha=0.9, frameon=True, edgecolor="#cccccc")
    ax = axes[1]
    ax.plot(tds, [get(t, "soft_fraction_percent") for t in tds], color=C1, marker="o", ms=4)
    ax.set_xlabel("dead time, ns"); ax.set_ylabel("plane with all eight switches soft, %"); ax.set_ylim(0, 100)
    ax.set_title("Soft-switched share of the plane", color=TEXT)
    ax = axes[2]
    for (phi, w), col in zip(wav.items(), (C1, C2, C3)):
        ax.plot(w["t_ns"], np.array(w["u1_V"]), color=col, label=f"{w['p_link_W']/1e3:.1f} kW (commanded {phi}°)")
    ax.axvline(-100, color="#999999", lw=0.8); ax.axvline(100, color="#999999", lw=0.8)
    ax.text(-97, 880, "gate off", fontsize=7.5, color=TEXT); ax.text(103, 880, "gate on", fontsize=7.5, color=TEXT)
    ax.set_ylim(-850, 980)
    ax.set_xlim(-150, 300); ax.set_xlabel("time from the ideal switching instant, ns"); ax.set_ylabel("800 V bridge output voltage, V")
    ax.set_title("400 V: the current reverses inside the dead time\nand the bridge voltage falls back before gate-on", color=TEXT)
    ax.legend(fontsize=7.5, loc="lower right")
    b200, b100 = get(200, "boundary1_400V_W") / 1e3, get(100, "boundary1_400V_W") / 1e3
    fig.suptitle(f"The dead time sets the boundary of this design: at 400 V the leading bridge stays soft down to {b100:.1f} kW with 100 ns, only down to {b200:.1f} kW with 200 ns",
                 color=TEXT, fontsize=10, x=0.01, ha="left")
    _caption(fig, "Model result (criterion C). Sensitivity grid: port-2 voltage in 10 V steps, commanded phase shift in 0.5 degree steps. "
                  "A value of 10 kW means not soft-switched anywhere up to rated power. Not a measurement.")
    fig.subplots_adjust(left=0.06, right=0.985, top=0.8, bottom=0.17, wspace=0.27)
    fig.savefig(FIG / "fig2_dead_time.png", dpi=170)
    plt.close(fig)


def fig_confirmation():
    path = RESULTS / "confirmation.csv"
    if not path.exists():
        return
    rows = _csv(path)
    conf = json.loads((RESULTS / "confirmation.json").read_text())
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4), sharey=True)
    for ax, b, name in zip(axes, (1, 2), ("800 V bridge", "400 V bridge")):
        for v2, col, mk in ((350.0, C1, "o"), (400.0, C2, "s"), (450.0, C3, "^")):
            rr = sorted([r for r in rows if float(r["v2_V"]) == v2 and float(r["phi_cmd_deg"]) >= 0], key=lambda r: float(r["phi_cmd_deg"]))
            x = [float(r["phi_cmd_deg"]) for r in rr]
            bus = 800.0 if b == 1 else v2
            ax.plot(x, [float(r[f"vds{b}_model_V"]) / bus for r in rr], color=col, lw=1.6, label=f"model, port 2 at {v2:.0f} V")
            ax.plot(x, [float(r[f"vds{b}_circuit_V"]) / bus for r in rr], color=col, ls="none", marker=mk, ms=6, mfc="none", mew=1.5,
                    label=f"circuit simulation, {v2:.0f} V")
        ax.axhline(0.05, color="#999999", lw=0.8, ls="--")
        ax.set_xlabel("commanded phase shift, degrees"); ax.set_title(f"{name}", color=TEXT)
        ax.set_ylim(-0.05, 1.1)
    axes[0].set_ylabel("drain voltage at turn-on / bus voltage")
    axes[1].legend(fontsize=7.5, loc="upper right", ncol=1)
    f1 = conf["fraction_within_10_percent_of_bus"]
    fig.suptitle(f"An independently written switched circuit gives the same turn-on voltages: {100*f1['bridge1']:.0f} % and {100*f1['bridge2']:.0f} % "
                 f"of the {conf['points']} grid points within 10 % of the bus voltage",
                 color=TEXT, fontsize=10, x=0.01, ha="left")
    _caption(fig, "Comparison of the model (lines) with a circuit simulation (ngspice, markers) written by the checker from the same raw inputs "
                  "with its own capacitance representation. Both leave out the same parasitics; this is not a measurement.")
    fig.subplots_adjust(left=0.07, right=0.985, top=0.86, bottom=0.17, wspace=0.06)
    fig.savefig(FIG / "fig3_circuit_confirmation.png", dpi=170)
    plt.close(fig)


def main():
    FIG.mkdir(exist_ok=True)
    fig_map()
    fig_dead_time()
    fig_confirmation()


if __name__ == "__main__":
    main()
