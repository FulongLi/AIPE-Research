#!/bin/sh
# Gate G2, all runs: run_g2.sh <work dir>
cd "$(dirname "$0")"
python3 g2_uncertainty.py "$1" strip 2 1.4 1 0.7 0.5 && python3 g2_uncertainty.py "$1" full 2 1.4 1
