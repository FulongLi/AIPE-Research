"""Diagnosis of gate G2: which area did the full-width grids really heat, and what does the strip chain give for that area?
Usage: g2_footprint_check.py <work dir>; needs the stored fields of run_g2.sh. Writes results/g2/footprint_check.json."""
import sys
import plate_sink as ps
from plate_sink import *
work = sys.argv[1]; s = Plate(1.0, 2.38, 6.76)
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../results/g2/")
U = json.load(open(RES + "speed.json"))["U_m_per_s"]; out = []
over = lambda e, lo, hi: np.clip(np.minimum(e[1:], hi) - np.maximum(e[:-1], lo), 0, None)
for f in ("2.0", "1.4", "1.0"):
    x, y, z = np.load(f"{work}/full_{f}/grid.npy", allow_pickle=True)
    cx, cy = (x[1:] + x[:-1]) / 2, (y[1:] + y[:-1]) / 2
    rect = []
    for a, b in FOOT:
        i, j = np.where(abs(cx - a) < FX / 2)[0], np.where(abs(cy - b) < FY / 2)[0]
        rect.append([x[i[0]], x[i[-1] + 1], y[j[0]], y[j[-1] + 1]])
    strip = f"{work}/strip_{f}"
    xc, dx, hA, Tb, q = film(strip, s, 800)
    # same total heat on the areas really heated: equal flux, as in the full-width case
    A = [(r[1] - r[0]) * (r[3] - r[2]) for r in rect]
    exact = whole_sink(s, xc, dx, hA, U, s.kf, s.kf)
    real = whole_sink(s, xc, dx, hA, U, s.kf, s.kf, rects=rect)
    full = json.load(open(RES + f"full_mesh{f}.json"))["R_footprints"]
    out.append({"mesh_factor": float(f), "heated_rectangles_mm": rect, "area_to_nominal": [a / (FX * FY) for a in A], "heat_share": [a / sum(A) for a in A], "full_width": full,
                "chain_nominal_footprints": exact, "chain_heated_rectangles": real,
                "step_percent_nominal": [100 * (p / q - 1) for p, q in zip(exact, full)], "step_percent_same_area": [100 * (p / q - 1) for p, q in zip(real, full)]})
    print(json.dumps(out[-1], default=float))
json.dump(out, open(RES + "footprint_check.json", "w"), indent=1, default=float)
