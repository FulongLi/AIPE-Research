"""One command for every number and figure of topic 001:  python src/run_all.py

Stages, in the order the pre-registration fixes: anchors -> map on development rows -> correction fitted on
development rows -> held-out band opened once -> design consequence -> figures -> the pages (README.md, claims.md, HARDWARE-STAGE.md). ``--stage`` runs one stage;
``--subset`` runs a small subset (N87 only; the held-out band in full, every 25th row elsewhere) into a separate results folder for the test.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import common  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stage", choices=["anchors", "map_dev", "correction", "heldout", "design", "figures", "report", "all"], default="all")
    ap.add_argument("--subset", action="store_true")
    ap.add_argument("--results", type=Path, default=None)
    args = ap.parse_args(argv)
    if args.results:
        common.RESULTS = args.results
        common.FIGURES = args.results / "figures"
    import stages
    order = ["anchors", "map_dev", "correction", "heldout", "design", "figures", "report"]
    for name in (order if args.stage == "all" else [args.stage]):
        print(f"== {name}", flush=True)
        getattr(stages, name)(subset=args.subset)
    if args.stage == "all":
        stages.manifest()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
