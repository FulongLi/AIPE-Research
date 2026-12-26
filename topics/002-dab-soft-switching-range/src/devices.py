"""Device output capacitance: scalars from the AIPE Semiconductor Database and the fitted law.

The database (v3.6.0) holds no capacitance-against-voltage curve. Its datasheet tier holds four
scalars per device: C_oss at one voltage, E_oss at one voltage, the energy-related capacitance
Co(er) and the time-related capacitance Co(tr) over a stated range. They are read through the
tool (``aipe_devices.api.Database``) when the release data asset is available
(``AIPE_DEVICES_DATA``), and cached in ``results/device_scalars.json`` with their record ids.
No curve or table is copied.

Law: C(v) = C_j0 / (1 + v/V_j)^m + C_lin, with charge Q(v) and stored energy E(v) in closed form.
"""

from __future__ import annotations

import json
import math
import os
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

TOPIC = Path(__file__).resolve().parents[1]
RESULTS = TOPIC / "results"
DATABASE_TAG = "v3.6.0"

# Which record, and the voltages the datasheet rows state. The structured conditions of the
# records leave out the ranges of Co(er)/Co(tr) and, for the 650 V part, the C_oss bias; the
# transcription keeps them as printed conditions ("VDS = 0...800 V", "VDS = 0 V to 400 V",
# "VDS = 0 V to 600 V"). They are conditions, not device values, and are stated here.
DEVICES = {
    "bridge1": {
        "part": "C4MS047120K",
        "record": "datasheet_wolfspeed_c4ms047120k",
        "canonical": "wolfspeed_c4ms047120k",
        "range_voltage_V": 800.0,   # Co(er), Co(tr): 0 to 800 V (printed condition)
        "coss_voltage_fallback_V": None,
    },
    "bridge2": {
        "part": "C3M0025065K",
        "record": "datasheet_wolfspeed_c3m0025065k",
        "canonical": "wolfspeed_c3m0025065k",
        "range_voltage_V": 400.0,   # Co(er), Co(tr): 0 to 400 V (printed condition)
        "coss_voltage_fallback_V": 600.0,  # C_oss row printed "VDS = 0 V to 600 V": read as at 600 V
    },
}


@dataclass(frozen=True)
class Cap:
    """Voltage-dependent output capacitance of one device (SI units)."""

    cj0: float
    vj: float
    m: float
    clin: float = 0.0
    scale: float = 1.0  # multiplies the whole capacitance (charge tolerance)

    def c(self, v):
        v = np.maximum(v, 0.0)
        return self.scale * (self.cj0 / (1.0 + v / self.vj) ** self.m + self.clin)

    def q(self, v):
        v = np.maximum(v, 0.0)
        s = 1.0 + v / self.vj
        return self.scale * (self.cj0 * self.vj / (1.0 - self.m) * (s ** (1.0 - self.m) - 1.0) + self.clin * v)

    def e(self, v):
        v = np.maximum(v, 0.0)
        s = 1.0 + v / self.vj
        m = self.m
        junction = self.cj0 * self.vj**2 * ((s ** (2.0 - m) - 1.0) / (2.0 - m) - (s ** (1.0 - m) - 1.0) / (1.0 - m))
        return self.scale * (junction + 0.5 * self.clin * v * v)

    def scaled(self, factor: float) -> "Cap":
        return Cap(self.cj0, self.vj, self.m, self.clin, self.scale * factor)


def linear_cap(c: float) -> Cap:
    """A constant capacitance in the same interface (for the closed-form anchors)."""
    return Cap(cj0=0.0, vj=1.0, m=0.5, clin=c)


def read_scalars_from_database() -> dict:
    """Read the scalars through the database tool. Needs the release data asset."""
    from aipe_devices.api import Database

    db = Database()
    out = {"database": "AIPE Semiconductor Database", "tag": DATABASE_TAG, "devices": {}}
    for key, meta in DEVICES.items():
        dev = db.get_device(meta["record"])
        src = dev["sources"][0]
        found = {}
        for rec in dev["records"]:
            name = rec["name"].lower()
            if name in ("coss", "eoss", "co_er", "co_tr") and name not in found:
                cond = rec.get("condition") or {}
                vds = (cond.get("drain_source_voltage") or {}).get("value")
                found[name] = {"record_id": rec["record_id"], "value": rec["value"], "unit": rec["unit"],
                               "drain_source_voltage_V": vds}
        if found["coss"]["drain_source_voltage_V"] is None:
            found["coss"]["drain_source_voltage_V"] = meta["coss_voltage_fallback_V"]
            found["coss"]["voltage_basis"] = "printed condition, bias given as a range; read as its upper end"
        for name in ("co_er", "co_tr"):
            found[name]["range_upper_voltage_V"] = meta["range_voltage_V"]
        out["devices"][key] = {
            "part": meta["part"],
            "record": meta["record"],
            "review_status": dev["review_status"],
            "source": src["name"],
            "rights_status": src["rights"]["status"],
            "values": found,
        }
    return out


def load_scalars() -> dict:
    """Scalars from the database if its data asset is installed, else from the cached result file."""
    path = RESULTS / "device_scalars.json"
    if os.environ.get("AIPE_DEVICES_DATA"):
        data = read_scalars_from_database()
        RESULTS.mkdir(exist_ok=True)
        path.write_text(json.dumps(data, indent=1) + "\n")
        return data
    return json.loads(path.read_text())


def _targets(dev: dict) -> dict:
    v = dev["values"]
    return {
        "c": (v["coss"]["drain_source_voltage_V"], v["coss"]["value"]),
        "e": (v["eoss"]["drain_source_voltage_V"], v["eoss"]["value"]),
        "er": (v["co_er"]["range_upper_voltage_V"], v["co_er"]["value"]),
        "tr": (v["co_tr"]["range_upper_voltage_V"], v["co_tr"]["value"]),
    }


def residuals(cap: Cap, tg: dict) -> dict:
    """Relative deviation of the law from each of the four scalars."""
    return {
        "coss": float(cap.c(tg["c"][0]) / tg["c"][1] - 1.0),
        "eoss": float(cap.e(tg["e"][0]) / tg["e"][1] - 1.0),
        "co_er": float(2.0 * cap.e(tg["er"][0]) / tg["er"][0] ** 2 / tg["er"][1] - 1.0),
        "co_tr": float(cap.q(tg["tr"][0]) / tg["tr"][0] / tg["tr"][1] - 1.0),
    }


def _fit(tg: dict, form: str) -> Cap:
    """Deterministic least squares from fixed starting points; the charge row weighted tenfold."""

    def unpack(x):
        if form == "junction_plus_constant":      # four parameters, four scalars
            return Cap(math.exp(x[0]), math.exp(x[1]), x[2], math.exp(x[3]))
        if form == "sqrt_plus_constant":          # exponent fixed at 0.5
            return Cap(math.exp(x[0]), math.exp(x[1]), 0.5, math.exp(x[2]))
        if form == "junction_only":               # no constant term
            return Cap(math.exp(x[0]), math.exp(x[1]), x[2], 0.0)
        raise ValueError(form)

    def res(x):
        r = residuals(unpack(x), tg)
        return np.array([r["coss"], r["eoss"], r["co_er"], 10.0 * r["co_tr"]])

    starts = {
        "junction_plus_constant": [math.log(1e-9), math.log(100.0), 3.0, math.log(1e-10)],
        "sqrt_plus_constant": [math.log(2e-9), math.log(5.0), math.log(2e-11)],
        "junction_only": [math.log(2e-9), math.log(5.0), 0.6],
    }[form]
    lo = [-np.inf, math.log(0.5)] + [-np.inf] * (len(starts) - 2)   # V_j at least 0.5 V
    hi = [np.inf, math.log(2000.0)] + [np.inf] * (len(starts) - 2)
    if form != "sqrt_plus_constant":
        lo[2], hi[2] = 0.05, 6.0
    best = None
    for dv in (0.0, 1.5, -1.5, 3.0):
        x0 = list(starts)
        x0[1] = min(max(x0[1] + dv, lo[1] + 1e-6), hi[1] - 1e-6)
        sol = least_squares(res, x0, bounds=(lo, hi), xtol=1e-15, ftol=1e-15, gtol=1e-15, max_nfev=5000)
        if best is None or sol.cost < best.cost:
            best = sol
    return unpack(best.x)


FORMS = ("junction_plus_constant", "sqrt_plus_constant", "junction_only")
NOMINAL_FORM = "junction_plus_constant"


def fit_all(scalars: dict | None = None) -> dict:
    """Fit every form to both devices; write ``results/coss_fit.json``; return the Cap objects."""
    scalars = scalars or load_scalars()
    caps, report = {}, {"database_tag": scalars["tag"], "law": "C(v) = cj0/(1+v/vj)^m + clin", "devices": {}}
    for key, dev in scalars["devices"].items():
        tg = _targets(dev)
        caps[key] = {}
        entry = {"part": dev["part"], "record": dev["record"], "forms": {}}
        for form in FORMS:
            cap = _fit(tg, form)
            caps[key][form] = cap
            vn = tg["tr"][0]
            entry["forms"][form] = {
                "parameters": {k: v for k, v in asdict(cap).items() if k != "scale"},
                "relative_deviation_from_scalars": residuals(cap, tg),
                "charge_at_nominal_bus_C": float(cap.q(vn)),
                "stored_energy_at_nominal_bus_J": float(cap.e(vn)),
                "nominal_bus_V": vn,
            }
        # the scalars against each other, as read (no law involved): energy implied by Co(er), charge by
        # Co(tr), and the mean capacitance between the Co(er) voltage and the E_oss voltage that the two
        # energies imply, to be compared with C_oss printed at the upper voltage
        vr, ve = tg["er"][0], tg["e"][0]
        e_er = 0.5 * tg["er"][1] * vr**2
        entry["scalar_consistency"] = {
            "energy_from_co_er_J": e_er, "at_V": vr, "eoss_J": tg["e"][1], "eoss_at_V": ve,
            "charge_from_co_tr_C": tg["tr"][1] * tg["tr"][0],
            "mean_capacitance_between_the_two_energy_voltages_F": 2 * (tg["e"][1] - e_er) / (ve**2 - vr**2),
            "coss_F": tg["c"][1], "coss_at_V": tg["c"][0],
            "ratio_co_tr_over_co_er": tg["tr"][1] / tg["er"][1],
            "note": "consistent if the implied mean capacitance lies a little above C_oss at the upper voltage "
                    "and Co(tr) exceeds Co(er), as for any capacitance that falls with voltage"}
        # charge at the port-2 voltage extremes under each form (model, not data, away from the pinned voltage)
        entry["charge_by_form_C"] = {f"{v:g} V": {form: float(caps[key][form].q(v)) for form in FORMS}
                                     for v in ((700.0, 800.0) if key == "bridge1" else (350.0, 400.0, 450.0))}
        report["devices"][key] = entry
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "coss_fit.json").write_text(json.dumps(report, indent=1) + "\n")
    return caps


if __name__ == "__main__":
    fit_all()
    print((RESULTS / "coss_fit.json").read_text())
