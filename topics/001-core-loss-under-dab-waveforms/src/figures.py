"""Figures of the topic page, drawn from results/ only. AIPE figure style (AGENTS.md section 8)."""
from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

import common

COLOURS = ["#1f6f9c", "#c8641e", "#2e9463", "#8a5fb5"]
TEXT = "#222222"


def _style() -> None:
    plt.rcParams.update({"figure.facecolor": "#fbfbf9", "axes.facecolor": "#fbfbf9", "savefig.facecolor": "#fbfbf9",
                         "axes.edgecolor": "#666666", "axes.labelcolor": TEXT, "xtick.color": TEXT, "ytick.color": TEXT, "text.color": TEXT,
                         "axes.grid": True, "grid.color": "#dddddd", "grid.linewidth": 0.6, "font.size": 9.5, "axes.titlesize": 10.5,
                         "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.spines.top": False, "axes.spines.right": False,
                         "legend.frameon": False, "figure.dpi": 150})


def _save(fig, name: str, note: str) -> None:
    fig.text(0.01, -0.035, note, fontsize=7.5, color="#555555", ha="left", va="top")
    common.FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(common.FIGURES / name, bbox_inches="tight")
    plt.close(fig)


def fig_design_point() -> None:
    d = pd.read_csv(common.RESULTS / "design_fixed_published.csv")
    d = d[(d.v2_V == 400) & (d.T_degC <= 90) & d.measured_covered]
    fig, ax = plt.subplots(figsize=(6.4, 3.9))
    for colour, (dwell, g) in zip(COLOURS, d.groupby("dwell_fraction")):
        label = "50 % triangle (reference design)" if dwell == 0 else f"flat trapezoid, dwell {dwell:g}" + (" (nominal phase shift)" if dwell == 0.125 else "")
        ax.plot(g.T_degC, 100 * g.e_tool, marker="o", color=colour, label=label, linewidth=1.8)
    ax.axhline(0, color="#666666", linewidth=0.8)
    lo = d[(d.dwell_fraction == 0)].set_index("T_degC").e_tool
    ax.set_title(f"At the design point iGSE overestimates the measured loss by {100*lo[25]:.0f} % at 25 degC\n"
                 f"and is within {100*abs(lo[[70, 90]]).max():.0f} % at 70 to 90 degC; dwell lowers the error")
    ax.set_xlabel("core temperature of the measurement (degC)")
    ax.set_ylabel("iGSE (shipped sets) / measured - 1 (%)")
    ax.set_xticks([25, 50, 70, 90])
    ax.legend(fontsize=8)
    _save(fig, "fig1_design_point_error.png",
          "Comparison of the design tool's model with open measurements (Princeton MagNet, N87 toroid): 100 kHz, 0.146 T, zero DC bias.")


def fig_dwell() -> None:
    a = pd.read_csv(common.RESULTS / "map_heldout_by_waveform_T.csv")
    a = a[(a.material == "N87") & (a.model == "M2") & (a.n >= 20)]
    x = {"triangular 50 %": 0.0, "trapezoidal dwell 0.2": 0.2, "trapezoidal dwell 0.4": 0.4, "trapezoidal dwell 0.6": 0.6, "trapezoidal dwell 0.8": 0.8}
    a = a[a.wclass.isin(x)].assign(dwell=lambda t: t.wclass.map(x))
    fig, ax = plt.subplots(figsize=(6.4, 3.9))
    for colour, (T, g) in zip(COLOURS, a.groupby("T")):
        g = g.sort_values("dwell")
        ax.plot(g.dwell, 100 * g.median_e, marker="o", color=colour, label=f"{T} degC", linewidth=1.8)
    ax.axhline(0, color="#666666", linewidth=0.8)
    worst = a[a.dwell == 0.8].median_e
    ax.set_title(f"iGSE falls behind the measured loss as the flux dwells: median error {100*worst.min():.0f} to {100*worst.max():.0f} %\n"
                 "at a dwell fraction of 0.8 (N87, 85 to 120 kHz, zero bias)")
    ax.set_xlabel("dwell fraction of the period (0 = triangle)")
    ax.set_ylabel("iGSE (shipped sets) / measured - 1 (%)")
    ax.legend(title="temperature", fontsize=8)
    _save(fig, "fig2_error_vs_dwell.png",
          "Comparison with open measurements (Princeton MagNet, N87 toroid), held-out band, all flux amplitudes; median over rows.")


def fig_bias() -> None:
    b = pd.read_csv(common.RESULTS / "map_heldout_by_bias.csv")
    b = b[(b.material == "N87") & (b.model == "M2") & (b.n >= 20) & (b.wclass == "triangular 50 %") & (b.Bband == "0.03-0.1 T")]
    c = pd.read_csv(common.RESULTS / "correction_heldout.csv")
    c = c[c.material == "N87"]
    v = json.loads((common.RESULTS / "heldout_verdicts.json").read_text())["correction"]["N87"]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9.6, 3.9), gridspec_kw={"width_ratios": [1, 1.15]})
    for colour, (T, g) in zip(COLOURS, b.groupby("T")):
        g = g.sort_values("Hband")
        ax.plot(g.Hband, 100 * g.median_e, marker="o", color=colour, label=f"{T} degC", linewidth=1.8)
    ax.axhline(0, color="#666666", linewidth=0.8)
    ax.set_xlabel("DC bias field (A/m)")
    ax.set_ylabel("iGSE / measured - 1 (%), median")
    ax.set_xticks([0, 15, 30, 45])
    ax.legend(title="temperature", fontsize=8)
    ax.set_title("DC bias is not in the model: at 30 A/m\niGSE gives about half the measured loss")
    regions = [r for r in ["biased (|H_dc| > 2 A/m)", "biased, DAB waveforms", "biased, design box, triangular 50 %"] if r in set(c.region)]
    names = {"biased (|H_dc| > 2 A/m)": "all biased rows", "biased, DAB waveforms": "biased,\nDAB waveforms", "biased, design box, triangular 50 %": "biased, design box,\n50 % triangle"}
    for i, (key, label) in enumerate([("uncorrected", "iGSE as shipped"), ("baseline", "iGSE refitted on the same rows"), ("corrected", "iGSE with bias factor")]):
        vals = [100 * float(c[c.region == r][f"median_abs_e_{key}"].iloc[0]) for r in regions]
        bx.bar([j + (i - 1) * 0.26 for j in range(len(regions))], vals, width=0.24, color=COLOURS[i], label=label)
    bx.set_xticks(range(len(regions)))
    bx.set_xticklabels([names[r] for r in regions], fontsize=8)
    bx.set_ylabel("median absolute error (%)")
    bx.set_ylim(0, bx.get_ylim()[1] * 1.3)
    bx.legend(fontsize=8, loc="upper right")
    bx.set_title(f"The two-parameter bias factor cuts the error by {100*v['reduction_of_median_abs_e_vs_baseline']:.0f} %\nagainst the refit on held-out rows, but not in the design box")
    _save(fig, "fig3_dc_bias.png",
          "Comparison with open measurements (Princeton MagNet, N87 toroid), held-out band 85 to 120 kHz. Left: 50 % triangle, 0.03 to 0.1 T.")


def make() -> None:
    _style()
    fig_design_point()
    fig_dwell()
    fig_bias()
