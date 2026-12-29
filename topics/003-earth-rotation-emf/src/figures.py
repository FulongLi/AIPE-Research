"""The three figures, drawn only from results/ (and review/results/ for route B)."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
load = lambda p: json.loads((ROOT / p).read_text())
C1, C2, C3, C4 = "#1f6f9c", "#c8641e", "#2e9463", "#8a5fb5"
T = "#222222"
plt.rcParams.update({"figure.facecolor": "#fbfbf9", "axes.facecolor": "#fbfbf9", "savefig.facecolor": "#fbfbf9", "text.color": T,
                     "axes.labelcolor": T, "xtick.color": T, "ytick.color": T, "axes.edgecolor": "#888888", "axes.grid": True,
                     "grid.color": "#dddddd", "grid.linewidth": .6, "font.size": 9, "legend.frameon": False, "axes.axisbelow": True})


def finish(fig, title, caption, name):
    fig.suptitle(title, x=.01, ha="left", fontsize=11)
    fig.text(.01, .01, caption, fontsize=7.5, color="#555555", ha="left", va="bottom")
    fig.savefig(ROOT / "figures" / name, dpi=200); plt.close(fig)


def fig1():
    a = load("results/q1_route_a.json")
    c = a["controls"]
    slip, v = [1.0], [abs(a["cases"]["streaming/open/undisturbed"]["end"]["voltage_shell_lead_V"])]
    for s in (1e-3, 1e-4, 1e-5):
        slip.append(s); v.append(abs(c[f"slip_{s:.0e}_V"]["value"]))
    fig, ax = plt.subplots(figsize=(7.4, 4.6)); fig.subplots_adjust(.11, .2, .97, .88)
    ax.loglog(slip, np.array(v) * 1e6, "o-", color=C1, lw=2, ms=6, label="route A, series")
    pb = ROOT / "review/results/route_b.json"
    if pb.exists():
        pts = route_b_points(json.loads(pb.read_text()))
        if pts:
            ax.loglog(*zip(*pts), "s", color=C2, ms=9, mfc="none", mew=2, label="route B, finite elements (checker)")
    ax.axhline(17.3, color="#777777", lw=1.2, ls="--"); ax.text(1.2, 21, "published reading 17.3 µV", ha="right", fontsize=8)
    ax.axhline(.14, color="#777777", lw=1, ls=":"); ax.text(1.2, .165, "threshold for zero, 0.14 µV", ha="right", fontsize=8)
    ax.text(2e-5, .022, "The device itself has slip 0. Its calculated voltage is zero\nto within the numerical floor and lies outside this logarithmic plot.", fontsize=8.5, va="bottom")
    ax.set_xlim(5e-6, 1.5); ax.set_ylim(.015, 3e4)
    ax.set_xlabel("slip: share of the speed at which material moves against the magnetic shape"); ax.set_ylabel("open-circuit voltage, µV")
    ax.legend(loc="upper left")
    finish(fig, "The voltage follows the slip between material and magnetic shape; the device has none",
           "Calculation, Maxwell's equations with Ohm's law, cross-section of shell, return lead and meter. Not a measurement.", "fig1_slip.png")


def route_b_points(b):
    """(slip, uV) pairs the checker delivered; see review/results/route_b.json."""
    v = lambda job: abs(b["jobs"][job]["out"]["uniform/open"]["voltage_V"]) * 1e6
    return [(1.0, v("streaming")), (1e-3, v("slip1e-3")), (1e-4, v("slip1e-4"))]


def fig2():
    r = load("results/q2_refit.json")
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 4.4), sharey=True, gridspec_kw={"width_ratios": [4, 1.5]}); fig.subplots_adjust(.08, .2, .98, .87, wspace=.05)
    sets = (("shell_voltage", "shell, laboratory", C1, "o"), ("solid_voltage", "solid cylinder, laboratory", C2, "s"), ("shell_voltage_site_B", "shell, second site", C3, "^"))
    for i, (k, lab, c, m) in enumerate(sets):
        f = r[k]["fit"]
        for ax, names in ((axs[0], ["offset_0", "offset_90", "offset_180", "offset_270"]), (axs[1], ["reversing_o"])):
            y = np.array([f[n]["value"] for n in names]); iv = np.array([f[n]["interval_95"] for n in names])
            ax.errorbar(np.arange(len(names)) + (i - 1) * .17, y, yerr=np.abs(iv.T - y), fmt=m, color=c, ms=6, lw=2, capsize=3, label=lab)
    axs[0].set_xticks(range(4), ["0°", "90°", "180°", "270°"]); axs[1].set_xticks([0], ["reversing part\n(180° minus 0°)/2"]); axs[1].set_xlim(-.6, .6)
    axs[0].set_xlabel("orientation of the piece"); axs[0].set_ylabel("voltage at equal end temperatures, µV")
    for ax in axs:
        ax.axhline(0, color="#777777", lw=1)
    axs[0].legend(loc="upper left", fontsize=8)
    finish(fig, "The deposited data hold the published signal; the solid cylinder is not at zero at 90° and 270°",
           "Refit of open measurements (doi 10.5281/zenodo.14676436, CC BY 4.0). Bars: widest of several 95 % intervals; runs are not published separately.", "fig2_refit.png")


def fig3():
    m = load("results/q2_mill.json")["mechanisms"]
    names = {"M2 clip": "clip partly at air temperature", "M1 probe": "probe reads partly air", "M3 probe and clip": "probe and clip together",
             "M4 with draught": "the same with a draught in the bore", "M12 uneven Seebeck, spot": "uneven material and a warm spot",
             "M6 positions": "positions of clips and probes", "M11 pick-up": "rectified pick-up", "M9 uneven Seebeck": "uneven material, even surroundings",
             "M8 Nernst": "Nernst voltage", "M10 flux change": "changing magnetic flux", "M5 fixed offsets": "fixed offsets of meter and probes", "M7 Seebeck of field": "Seebeck coefficient depending on field"}
    fig, ax = plt.subplots(figsize=(8.6, 5)); fig.subplots_adjust(.31, .16, .83, .9)
    lo = 1e-3
    for i, (k, lab) in enumerate(names.items()):
        med, p95, mx = m[k]["size_of_reversing_part_uV_50_95_max"]
        c = C2 if m[k]["A"]["verdict"] == "undetermined" else C1
        y = len(names) - 1 - i
        if mx > lo:
            ax.plot([max(med, lo), p95], [y, y], color=c, lw=7, solid_capstyle="butt"); ax.plot([p95, mx], [y, y], color=c, lw=2)
        else:
            ax.text(lo * 1.15, y, "below 0.001 µV", va="center", fontsize=8)
        ax.text(1.02, y, m[k]["A"]["verdict"], transform=ax.get_yaxis_transform(), va="center", fontsize=8.5)
    ax.axvline(17.3, color="#777777", ls="--", lw=1.2); ax.text(17.3, len(names) - .55, " 17.3 µV", ha="left", fontsize=8)
    ax.set_yticks(range(len(names)), list(names.values())[::-1]); ax.set_xscale("log"); ax.set_xlim(lo, 200); ax.set_ylim(-.6, len(names) - .1)
    ax.set_xlabel("reversing part each error can give, µV (thick: median to 95 % of draws; thin: largest draw)")
    finish(fig, "Several errors are large enough, but none reproduces the whole published pattern in the ranges assumed",
           "Model with assumed ranges, 100,000 draws each. Right: verdict against all published conditions at once (orange: undetermined).", "fig3_errors.png")


if __name__ == "__main__":
    fig1(); fig2(); fig3()
