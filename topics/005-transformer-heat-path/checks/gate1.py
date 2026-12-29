"""Gate G1: the 3-D heat model under the AIPE tool's assumptions, relaxed one after the other
(core, wire and winding height isothermal; outer primary cooled over the secondary's height).
Tool: 62.4 K at mid-build of the secondary, 61.0 and 54.5 K for the primaries, core 34.6 K."""
import json, sys
from dataclasses import replace
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from model import Design, Heat, Phys

LOSS = (21.152, 9.282, 6.619); out = {}
base = Phys(packed=True, k_pack=.8, k_air=.03)
def run(name, ph, **kw):
    h = Heat(Design(potted=False), ph, "A", tool=True, **kw); r = h.solve(fixed=LOSS); T = h.T
    mid = [float((T[h.idW[h.wid == w]] * h.vol[h.wid == w]).sum() / h.vol[h.wid == w].sum()) - 40 for w in range(3)]
    out[name] = dict(winding_means_K=mid, hot_K=r["hot"] - 40, core_mean_K=r["core_mean"] - 40, core_max_K=r["core_max"] - 40)
    print(f"{name:46s} winding means {np.round(mid, 1)} hottest {r['hot'] - 40:.1f} core mean {r['core_mean'] - 40:.1f} max {r['core_max'] - 40:.1f}")
iso = replace(base, k_fe=1e5, k_along=1e5); area = .0372701 / .0261008   # the tool cools the outer primary over the secondary's height
run("all of the tool's assumptions", iso, end_area=area, k_height=1e5)
run("same, half mesh", iso, end_area=area, k_height=1e5, scale=.5)
run("sections not isothermal over the height", iso, end_area=area)
run("cooled area = height of the outer primary", iso)
run("wire 154 W/mK along", replace(base, k_fe=1e5))
run("ferrite 4 W/mK", replace(base, k_along=1e5))
run("both real", base)
d = out["all of the tool's assumptions"]
tool = (61.04, 62.38, 54.55, 34.57)
diff = [a - b for a, b in zip(d["winding_means_K"] + [d["core_mean_K"]], tool)]
out["difference_to_tool_K"] = diff; out["passed"] = bool(max(map(abs, diff)) < 4); print("difference to the tool, K:", np.round(diff, 2), "passed" if out["passed"] else "FAILED")
json.dump(out, open(Path(__file__).resolve().parents[1] / "results" / "gate1.json", "w"), indent=1)
