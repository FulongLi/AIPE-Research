#!/bin/sh
# Gate G2, all runs: run_g2.sh <work dir>
cd "$(dirname "$0")"
python3 g2_uncertainty.py "$1" strip 2 1.4 1 0.7 0.5 && python3 g2_uncertainty.py "$1" full 2 1.4 1
# repeat after the first evaluation failed: grid lines on the device outlines
python3 g2_footprint_check.py "$1" && python3 g2_uncertainty.py "$1" aligned 1.4 1
