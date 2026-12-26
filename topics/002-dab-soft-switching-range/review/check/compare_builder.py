#!/usr/bin/env python3
"""Checker's own comparison of the builder's grid prediction with the checker's circuit (claim C8).

    python review/check/compare_builder.py   (from the topic directory; reads results/grid_prediction.csv,
                                              results/boundaries.csv, results/sensitivities.csv and the
                                              checker's files; writes review/results/check_comparison.json)

Reads builder result files only; runs none of the builder's code.
"""
import csv
import json
from pathlib import Path

TOPIC = Path(__file__).resolve().parents[2]
R = TOPIC / "review" / "results"
B = {(float(r["v2_V"]), float(r["phi_cmd_deg"])): r for r in csv.DictReader((TOPIC / "results" / "grid_prediction.csv").open())}
S = {(float(r["v2_V"]), float(r["phi_deg"])): r for r in csv.DictReader((R / "sim_grid.csv").open())}
assert set(B) == set(S)
rows, n = [], {1: 0, 2: 0}
worst = {1: 0.0, 2: 0.0, "p1": 0.0, "p2": 0.0}
disagree = []
for k in sorted(S):
    b, s = B[k], S[k]
    row = {"v2_V": k[0], "phi_deg": k[1]}
    for br, bus in ((1, 800.0), (2, k[0])):
        vc = max(float(s[f"vds_on_max_b{br}_V"]), 0.0)      # the incoming diode's -0.9 V counts as 0 V
        vm = float(b[f"vds_on_bridge{br}_V"])
        d = (vc - vm) / bus
        row[f"model_b{br}_V"], row[f"circuit_b{br}_V"], row[f"diff_b{br}_over_bus"] = vm, vc, d
        n[br] += abs(d) <= 0.10
        worst[br] = max(worst[br], abs(d))
        if (vc <= 0.05 * bus) != (vm <= 0.05 * bus):
            disagree.append([k[0], k[1], br])
    for port in ("p1", "p2"):
        d = (float(s[f"{port}_W"]) - float(b["p_link_W"])) / 10e3
        row[f"circuit_{port}_minus_model_over_rated"] = d
        worst[port] = max(worst[port], abs(d))
    rows.append(row)
cb = json.loads((R / "check_boundaries.json").read_text())["configurations"]
bb = {float(r["v2_V"]): r for r in csv.DictReader((TOPIC / "results" / "boundaries.csv").open())}
sens = {r["name"]: r for r in csv.DictReader((TOPIC / "results" / "sensitivities.csv").open())}
fine = []
for label, v2, br, model in (
        ("400V_200ns", 400.0, 1, float(bb[400.0]["C_bridge1_W"])), ("400V_200ns", 400.0, 2, float(bb[400.0]["C_bridge2_W"])),
        ("350V_200ns", 350.0, 2, float(bb[350.0]["C_bridge2_W"])), ("375V_200ns", 375.0, 2, float(bb[375.0]["C_bridge2_W"])),
        ("425V_200ns", 425.0, 1, float(bb[425.0]["C_bridge1_W"])), ("450V_200ns", 450.0, 1, float(bb[450.0]["C_bridge1_W"])),
        ("400V_100ns", 400.0, 1, float(sens["dead_time_ns=100"]["boundary1_400V_W"])),
        ("400V_150ns", 400.0, 1, float(sens["dead_time_ns=150"]["boundary1_400V_W"])),
        ("400V_300ns", 400.0, 1, float(sens["dead_time_ns=300"]["boundary1_400V_W"])),
        ("400V_100ns", 400.0, 2, float(sens["dead_time_ns=100"]["boundary2_400V_W"])),
        ("400V_150ns", 400.0, 2, float(sens["dead_time_ns=150"]["boundary2_400V_W"])),
        ("400V_300ns", 400.0, 2, float(sens["dead_time_ns=300"]["boundary2_400V_W"]))):
    c = cb[label][f"bridge{br}"]["boundary_p2_W"]
    fine.append({"configuration": label, "bridge": br, "model_W": model, "circuit_W": c,
                 "circuit_minus_model_W": None if model == float("inf") else c - model})
out = {"what": "Builder's model (results/grid_prediction.csv, boundaries.csv, sensitivities.csv) against the "
               "checker's circuit, computed by the checker",
       "points": len(rows),
       "within_10pct_of_bus": {"bridge1": n[1], "bridge2": n[2]},
       "max_abs_difference_over_bus": {"bridge1": worst[1], "bridge2": worst[2]},
       "max_abs_power_difference_over_rated": {"against_circuit_p1": worst["p1"], "against_circuit_p2": worst["p2"]},
       "soft_or_not_at_5pct_disagreements": disagree,
       "finely_resolved_boundaries": fine, "per_point": rows}
(R / "check_comparison.json").write_text(json.dumps(out, indent=1).replace("Infinity", '"inf"') + "\n")
print(json.dumps({k: v for k, v in out.items() if k != "per_point"}, indent=1))
