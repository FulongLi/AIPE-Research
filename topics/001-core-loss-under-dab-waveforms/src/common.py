"""Shared paths, data access and region definitions for topic 001.

Data are fetched at run time from the pinned AIPE Magnetics Database package
(CLI ``aipe-magnetics-db``) into ``data/cache`` (not committed) and verified
against the checksum the database records for each table.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

TOPIC = Path(__file__).resolve().parents[1]
RESULTS = TOPIC / "results"
FIGURES = TOPIC / "figures"
CACHE = Path(os.environ.get("AIPE001_CACHE", TOPIC / "data" / "cache"))

# grade -> (measurement record id, material query of the design tool)
MATERIALS = {
    "N87": "n87", "3C90": "3c90", "3C94": "3c94", "3E6": "3e6", "3F4": "3f4",
    "77": "77", "78": "78", "N27": "n27", "N30": "n30", "N49": "n49",
}
HELD_BAND = (85e3, 120e3)          # Hz, held out (pre-registration)
DESIGN_BOX_B = (0.10, 0.20)        # T
ZERO_BIAS = 2.0                    # A/m, |H_dc| <= this counts as zero bias
F_EDGES = [45e3, 56.5e3, 75e3, 85e3, 120e3, 150e3, 190e3, 240e3, 300e3, 375e3, 460e3]
B_EDGES = [0.01, 0.03, 0.1, 0.2, 0.3]
H_EDGES = [-ZERO_BIAS, ZERO_BIAS, 22.5, 37.5, 52.5, 67.5]   # the table's bias levels are 0, 15, 30, 45, 60 A/m
H_LABELS = ["0", "15", "30", "45", "60"]


def record_id(grade: str) -> str:
    return f"measurement.princeton-magnet-{MATERIALS[grade]}-core-loss"


def _cli(*args: str) -> str:
    exe = Path(sys.executable).parent / "aipe-magnetics-db"
    return subprocess.run([str(exe), *args], check=True, capture_output=True, text=True).stdout


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def record(grade: str) -> dict:
    return json.loads(_cli("record", record_id(grade)))


def load_table(grade: str) -> pd.DataFrame:
    """The whole measured table of one material, with derived region labels."""
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{MATERIALS[grade]}.csv"
    if not path.exists():
        _cli("measurements", "table", record_id(grade), "--csv", str(path), "--allow-download")
    d = pd.read_csv(path)
    d.columns = ["f", "B", "H", "dp", "dn", "wf", "T_K", "P"]
    d["T"] = (d["T_K"] - 273.15).round().astype(int)       # degC set point
    return label(d)


def label(d: pd.DataFrame) -> pd.DataFrame:
    d = d.copy()
    d["held"] = d.f.between(*HELD_BAND)
    d["fband"] = pd.cut(d.f, F_EDGES, labels=[f"{a/1e3:g}-{b/1e3:g} kHz" for a, b in zip(F_EDGES, F_EDGES[1:])]).astype(str)
    d["Bband"] = pd.cut(d.B, B_EDGES, labels=[f"{a:g}-{b:g} T" for a, b in zip(B_EDGES, B_EDGES[1:])]).astype(str)
    d["Hband"] = pd.cut(d.H, H_EDGES, labels=H_LABELS).astype(str)
    dwell = (1.0 - d.dp - d.dn).round(2)
    w = np.full(len(d), "other trapezoidal", dtype=object)
    sin, tri, trap = (d.wf == "sinusoidal").values, (d.wf == "triangular").values, (d.wf == "trapezoidal").values
    w[sin] = "sinusoidal"
    w[tri] = "triangular asymmetric"
    w[tri & ((d.dp - 0.5).abs() <= 0.05).values] = "triangular 50 %"
    sym = trap & ((d.dp - d.dn).abs() <= 0.05).values
    for x in (0.2, 0.4, 0.6, 0.8):
        w[sym & ((dwell - x).abs() <= 0.05).values] = f"trapezoidal dwell {x:g}"
    d["wclass"] = w
    d["dwell"] = np.where(trap, dwell, 0.0)
    d["dab"] = d.wclass.str.startswith("triangular 50") | d.wclass.str.startswith("trapezoidal dwell")
    return d


def summarise(e: pd.Series) -> dict:
    e = e.dropna()
    if len(e) == 0:
        return {"n": 0}
    return {"n": int(len(e)), "median_e": float(e.median()), "p05_e": float(e.quantile(0.05)), "p95_e": float(e.quantile(0.95)),
            "median_abs_e": float(e.abs().median()), "share_negative": float((e < 0).mean())}


def write_json(name: str, payload) -> Path:
    RESULTS.mkdir(exist_ok=True)
    path = RESULTS / name
    path.write_text(json.dumps(payload, indent=1, sort_keys=True, default=float) + "\n")
    return path


PUBLISHED_DESIGN_URL = ("https://raw.githubusercontent.com/AIPE-Labs/AIPE-Workflows/e0d11fb5dc48f56d6843c7e042d74b1f6ca423d8/"
                        "examples/dab-10kw/results-linux/tasks/magnetics-transformer-design/magnetics-design-result.json")


def published_design() -> tuple[dict, str]:
    """The published reference design record (AIPE-Workflows v0.5.1), fetched once and cached; returns it and its SHA-256."""
    import urllib.request
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / "published-magnetics-design-result.json"
    if not path.exists():
        with urllib.request.urlopen(PUBLISHED_DESIGN_URL, timeout=60) as r:
            path.write_bytes(r.read())
    return json.loads(path.read_text()), sha256(path)
