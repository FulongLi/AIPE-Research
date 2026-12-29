"""One command for every number and figure: python src/run_all.py (about 8 minutes on four cores).
Route B is run separately, see review/report.md."""
import hashlib
import json
import platform
import subprocess
import sys
import time
from importlib.metadata import version
from pathlib import Path

SRC = Path(__file__).resolve().parent
RES = SRC.parent / "results"


def main():
    for line in (SRC.parent / "data" / "SHA256SUMS").read_text().split("\n"):
        if line:
            h, name = line.split()
            assert hashlib.sha256((SRC.parent / "data" / name).read_bytes()).hexdigest() == h, name
    log = []
    for s in ("anchor_eq25", "q1_route_a", "q1_3d", "q1_verdict", "q2_duplicates", "q2_refit", "q2_mill", "hardware_predictions", "figures"):
        t = time.time()
        p = subprocess.run([sys.executable, str(SRC / f"{s}.py")], capture_output=True, text=True)
        log.append(f"### {s}.py, exit {p.returncode}\n{p.stdout}{p.stderr}")
        print(s, "ok" if p.returncode == 0 else p.stderr, f"{time.time() - t:.0f} s", flush=True)
        p.check_returncode()
    (RES / "run_log.txt").write_text("\n".join(log))
    env = {"python": platform.python_version(), "system": platform.platform(), **{k: version(k) for k in ("numpy", "scipy", "matplotlib", "openpyxl", "ngsolve")}}
    (RES / "environment.json").write_text(json.dumps(env, indent=1) + "\n")
    files = sorted(f for f in RES.iterdir() if f.name != "SHA256SUMS")
    (RES / "SHA256SUMS").write_text("".join(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}\n" for f in files))


if __name__ == "__main__":
    main()
