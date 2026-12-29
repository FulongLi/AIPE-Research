"""Runs every route B job (two at a time) and writes review/results/route_b.json.

Usage: python run_all.py [scratch directory]   (finished jobs there are reused)
"""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from importlib.metadata import version
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOBS = ["static", "static:h2", "streaming-lowsigma", "streaming-lowsigma:h2", "solid-device",
        "slip1e-4", "slip1e-3", "slip1e-4-deform", "slip1e-4:h2", "slip1e-4:t2",
        "device", "streaming", "applied", "device-deform",
        "device:t2", "streaming:t2", "applied:t2", "streaming:r1",
        "device:h2", "streaming:h2", "applied:h2", "solid-device:h2"]


def main():
    tmp = Path(sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp())
    tmp.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1",
               PYTHONDONTWRITEBYTECODE="1")

    def run(job):
        f = tmp / (job.replace(":", "_") + ".json")
        if not f.exists():
            with open(f.with_suffix(".log"), "w") as log:
                subprocess.run([sys.executable, str(HERE / "route_b_solver.py"), job, str(f)],
                               check=True, env=env, stdout=log, stderr=log)
        print("done", job, flush=True)
        return job, json.loads(f.read_text())

    with ThreadPoolExecutor(2) as ex:
        jobs = dict(ex.map(run, JOBS))
    out = dict(
        conventions="SI units; J, A along +z; voltage and current positive if they drive / are a "
                    "current through the shell along +z; job options: h2 half mesh size, "
                    "t2 half time step, r1 far boundary at 1 m instead of 2 m; "
                    "result keys: start/circuit",
        versions=dict(python=sys.version.split()[0],
                      **{p: version(p) for p in ("ngsolve", "netgen-mesher", "numpy", "scipy")}),
        jobs=jobs)
    dst = HERE.parent / "results" / "route_b.json"
    dst.parent.mkdir(exist_ok=True)
    dst.write_text(json.dumps(out, indent=1) + "\n")
    print("wrote", dst)


main()
