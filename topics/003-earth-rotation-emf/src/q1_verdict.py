"""The registered Q1 verdict from the files of route A and route B. Writes results/q1_verdict.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "results/q1_route_a.json").read_text())
B = json.loads((ROOT / "review/results/route_b.json").read_text())["jobs"]


def b_end(job, case):
    r = B[job]["out"][case]
    late = max(r.get("voltage_abs_max_25_to_50us_V", 0), abs(r["voltage_V"]))
    return {"V": r["voltage_V"], "late": late, "e": r["mean_J_over_sigma_times_L_V"], "I": r["current_A"]}


def main():
    TH = 0.14e-6
    ra = {k: v["end"] for k, v in A["cases"].items()}
    a_dev = max(max(abs(v["voltage_shell_lead_V"]), abs(v["volume_average_emf_V"])) for k, v in ra.items() if k.startswith("device"))
    b_dev = max(max(b_end(j, c)["late"], abs(b_end(j, c)["e"])) for j in ("device", "device:h2", "device:t2", "device-deform") for c in B[j]["out"])
    b_floor = max(max(b_end(j, c)["late"], abs(b_end(j, c)["e"])) for j in ("solid-device", "solid-device:h2") for c in B[j]["out"])
    target = A["controls"]["streaming_low_sigma_V"]["target"]
    sa, sb = ra["streaming/open/undisturbed"]["voltage_shell_lead_V"], b_end("streaming", "uniform/open")["V"]
    ia, ib = ra["streaming/short/undisturbed"]["current_A"], b_end("streaming", "uniform/R0")["I"]
    wall = A["controls"]["static_mean_Bx_T"]
    checks = {
        "static field, both routes within 0.1 %": abs(wall["relative_error"]) < 1e-3 and abs(B["static"]["out"]["wall"] / wall["target"] - 1) < 1e-3,
        "streaming at low conductivity within 1 %": abs(A["controls"]["streaming_low_sigma_V"]["relative_error"]) < .01 and abs(b_end("streaming-lowsigma", "uniform/open")["V"] / target - 1) < .01,
        "streaming at full conductivity, A against B within 1 %": abs(sa / sb - 1) < .01 and abs(ia / ib - 1) < .01,
        "floor below 0.14 uV": A["controls"]["solid_cylinder_floor"]["worst_V"] < TH and b_floor < TH,
        "small slip within 1 %": all(abs(v["relative_error"]) < .01 for k, v in A["controls"].items() if k.startswith("slip")) and abs(b_end("slip1e-4", "uniform/open")["V"] / (target * 1e-4) - 1) < .01,
        "half mesh and step below 0.05 uV": all(abs(x) < .05e-6 for c in A["convergence"].values() for x in c.values()) and all(
            abs(b_end(f"{j}:{q}", "uniform/open")["V"] - b_end(j, "uniform/open")["V"]) < .05e-6 for j in ("device", "streaming", "applied") for q in ("h2", "t2"))}
    ok, small = all(checks.values()), a_dev < TH and b_dev < TH
    out = {"checks": checks, "device_largest_V": {"route_A": a_dev, "route_B": b_dev}, "floor_solid_V": {"route_A": A["controls"]["solid_cylinder_floor"]["worst_V"], "route_B": b_floor},
           "streaming_open_V": {"route_A": sa, "route_B": sb, "closed_form_low_sigma": target}, "streaming_short_A": {"route_A": ia, "route_B": ib},
           "verdict": "claim refuted (the derivation, not the measurement)" if ok and small else "see registered rules"}
    (ROOT / "results/q1_verdict.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
