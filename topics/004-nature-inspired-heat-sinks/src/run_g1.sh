#!/bin/sh
# Gate G1, all runs (about 30 min on 4 cores): run_g1.sh <work dir>
cd "$(dirname "$0")"
for a in "2 sst 600" "1.42 sst 600" "1.42 laminar 800" "1 sst 800"; do
  set -- "$1" $a
  python3 g1_measured_sink.py "$1/$3_$2" $2 $3 $4 "../results/g1/$3_mesh$2.json" || echo "failed: $a"
done
