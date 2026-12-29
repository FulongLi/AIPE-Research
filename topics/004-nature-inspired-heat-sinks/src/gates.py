"""Verdicts of gates G0 to G2 from the stored results. Writes results/gates.json. Takes a second."""
import json, os
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../results/")
L = lambda f: json.load(open(R + f))
out = {}
a = L("anchor_plates.json")
out["G0"] = {"largest_error_percent": max(abs(v) for r in a["runs"] for v in r["error_percent"].values()), "limit_percent": 2.0}
g = [L(f"g1/sst_mesh{f}.json") for f in ("2", "1.42", "1")]
f = g[-1]
out["G1"] = {"R_by_mesh": [r["R_K_per_W"] for r in g], "to_measured_percent": 100 * (f["R_K_per_W"] / f["source_measured_R"] - 1), "limit_measured": 10.0,
             "to_source_simulation_percent": 100 * (f["R_K_per_W"] / f["source_simulated_R"] - 1), "limit_simulation": 7.0,
             "dp_Pa": f["dp_Pa"], "source_dp_Pa": f["source_simulated_dp_Pa"], "last_mesh_step_percent": 100 * (f["R_K_per_W"] / g[1]["R_K_per_W"] - 1)}
s = {m: L(f"g2/strip_mesh{m}.json") for m in ("2.0", "1.4", "1.0", "0.7", "0.5")}
w = {m: L(f"g2/full_mesh{m}.json") for m in ("2.0", "1.4", "1.0")}
hot = lambda r: max(r)
strip = {m: 100 * (hot(s[m]["R_one_conductivity"]) / hot(w[m]["R_footprints"]) - 1) for m in w}
pct = lambda p, q: 100 * abs(p / q - 1)
mesh = pct(hot(s["0.7"]["R_real"]), hot(s["0.5"]["R_real"]))
cg = s["0.5"]["R_real_conduction_grids"]
cond = pct(hot(cg[1]), hot(cg[2]))
steady = s["0.5"]["change_last_500_percent"][0]
worst = max(abs(v) for v in strip.values())
out["G2"] = {"R_hottest_by_strip_mesh": {m: hot(r["R_real"]) for m, r in s.items()}, "a_mesh_percent": mesh, "a_conduction_grid_percent": cond, "b_steady_percent": steady,
             "c_strip_step_percent_by_mesh": strip, "c_front_footprint_percent_by_mesh": {m: 100 * (s[m]["R_one_conductivity"][0] / w[m]["R_footprints"][0] - 1) for m in w},
             "full_change_last_500_percent": {m: r["change_last_500_percent"] for m, r in w.items()},
             "dp_strip_to_full_percent": {m: 100 * (s[m]["dp_Pa"] / w[m]["dp_Pa"] - 1) for m in w},
             "u_percent": mesh + cond + steady + worst, "limit_percent": 2.0}
out["G0"]["pass"] = out["G0"]["largest_error_percent"] <= 2
out["G1"]["pass"] = abs(out["G1"]["to_measured_percent"]) <= 10 and abs(out["G1"]["to_source_simulation_percent"]) <= 7
out["G2"]["pass"] = out["G2"]["u_percent"] <= 2
json.dump(out, open(R + "gates.json", "w"), indent=1)
print(json.dumps(out, indent=1))
