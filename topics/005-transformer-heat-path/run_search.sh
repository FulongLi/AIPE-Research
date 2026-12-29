#!/bin/sh
# Gates, then the first stage of the search. PY: python of the locked environment.
set -e
cd "$(dirname "$0")"; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
$PY checks/gates.py > results/gates.log 2>&1
$PY - <<'P'
import json, sys
g = json.load(open("results/gates.json"))
ok = all(v["passed"] for v in g["G2"].values()) and g["G3"]["passed"] and all(v["passed"] for v in g["G4"].values()) and json.load(open("results/gate1.json"))["passed"]
print("gates", "passed" if ok else "FAILED"); sys.exit(0 if ok else 1)
P
$PY src/search.py scan > results/scan.log 2>&1
$PY src/search.py run B1,Bstar,S1,S20 300 > results/search_1.log 2>&1
echo stage 1 done
