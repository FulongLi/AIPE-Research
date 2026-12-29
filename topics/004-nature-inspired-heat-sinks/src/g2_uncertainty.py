"""Gate G2: numerical uncertainty u of the baseline, before any nature-inspired design is run.

Baseline here is the provisional printed plate fin of the planning estimate (uniform fins, 1.0 mm wall, 2.38 mm gap,
6.76 mm base as drawn, 0.30 mm lost per wall); the searched B1 may differ slightly.
(a) mesh: strip on a mesh series, carried through whole-sink conduction to R;
(b) steadiness: change of R and pressure drop over the last 500 iterations;
(c) strip step: full-width conjugate case against strip + conduction on the same mesh, both with one conductivity.
Usage: g2_uncertainty.py <work dir> <strip|full|aligned> <mesh factors...>; results go to results/g2/.
"""
import sys
from plate_sink import *

work, part, facs = sys.argv[1], sys.argv[2], [float(f) for f in sys.argv[3:]]
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../results/g2")
os.makedirs(RES, exist_ok=True)
s = Plate(1.0, 2.38, 6.76)
TARGET = 0.358


def one(case, fac, U, full, iters, procs, aligned=False):
    info = build(case, s, fac, U, full, s.kf, iters, procs, aligned)
    rc, sec = run(case, procs)
    if rc:
        raise RuntimeError(case)
    return {**info, "mesh_factor": fac, "seconds": sec, **summary(case, s, U, full)}


ufile = RES + "/speed.json"
if not os.path.exists(ufile):
    U, log = 2.2, []
    for i in range(6):
        r = one(f"{work}/speed{i}", 1.0, U, False, 300, 2); log.append([U, r["air_power_W"]])
        if abs(r["air_power_W"] / TARGET - 1) < 1e-3:
            break
        U *= (TARGET / r["air_power_W"]) ** (1 / 2.5)
    json.dump({"U_m_per_s": U, "target_W": TARGET, "iterations": log}, open(ufile, "w"), indent=1)
U = json.load(open(ufile))["U_m_per_s"]
for f in facs:
    case = f"{work}/{part}_{f}"
    if part == "strip":
        r = one(case, f, U, False, 800, 2)
        xc, dx, hA, Tb, q = film(case, s, r["iterations"])
        r["R_real"] = whole_sink(s, xc, dx, hA, U, s.k, s.kf)
        r["R_one_conductivity"] = whole_sink(s, xc, dx, hA, U, s.kf, s.kf)
        r["R_uniform_flux_chain"] = whole_sink(s, xc, dx, hA, U, s.kf, s.kf, False)[0]
        if f == min(facs):
            fine = [whole_sink(s, xc, dx, hA, U, s.k, s.kf, ny_gap=n[0], ny_fin=n[1], nzb=n[2], nzf=n[3]) for n in ((2, 1, 5, 11), (3, 2, 8, 16), (4, 3, 12, 24))]
            r["R_real_conduction_grids"] = fine
    else:
        r = one(case, f, U, True, 800, 4, part == "aligned")
    json.dump(r, open(f"{RES}/{part}_mesh{f}.json", "w"), indent=1, default=float)
    print(json.dumps(r, default=float), flush=True)
