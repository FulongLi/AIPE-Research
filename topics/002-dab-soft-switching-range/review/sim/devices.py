"""Device scalars and the checker's output-capacitance representation.

Independent of the builder's code (``src/`` is not read or imported).

Data source: AIPE Semiconductor Database v3.6.0, datasheet-tier records, read
through ``aipe_devices`` at run time when ``AIPE_DEVICES_DATA`` is set. Only a
handful of scalars per device is used and written to
``review/results/device_scalars_checker.json`` (with record ids); no curve or
table is copied. Without the database the scalars are read from that file.

Capacitance representation (deliberately not a junction law):

    C(v) = C_inf + C_a * exp(-v / V_a) + C_b * exp(-v / V_b),   V_b = R * V_a

with closed forms

    Q(v) = C_inf v + C_a V_a (1 - exp(-v/V_a)) + C_b V_b (1 - exp(-v/V_b))
    E(v) = C_inf v^2 / 2 + sum_k C_k V_k^2 (1 - exp(-v/V_k) (1 + v/V_k))

The four unknowns (C_inf, C_a, V_a, C_b) are solved so that the four scalars
of the record are met: C_oss at its voltage, E_oss at its voltage, Co(er) and
Co(tr) over their printed voltage range. R (ratio of the two decay voltages) is
a free shape choice of the checker (default 8) because four scalars cannot fix
five parameters; it sets the low-voltage capacitance, about which the database
holds nothing.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

RESULTS = Path(__file__).resolve().parents[1] / "results"
SCALARS_JSON = RESULTS / "device_scalars_checker.json"
DATABASE = "AIPE Semiconductor Database v3.6.0 (datasheet tier, release data asset)"
DEVICE_IDS = {
    "primary": "datasheet_wolfspeed_c4ms047120k",
    "secondary": "datasheet_wolfspeed_c3m0025065k",
}
SHAPE_RATIO = 8.0


@dataclass(frozen=True)
class Scalars:
    device_id: str
    coss_F: float
    coss_at_V: float
    eoss_J: float
    eoss_at_V: float
    co_er_F: float
    co_tr_F: float
    co_range_V: float
    rds_on_ohm: float
    record_ids: dict
    notes: list


def _printed(flags: list[str]) -> str:
    for f in flags:
        if f.startswith("conditions_printed:"):
            return f[len("conditions_printed:"):]
    return ""


def _range_upper(printed: str) -> float | None:
    """Upper end of a printed 'VDS = 0...800 V' or 'VDS = 0 V to 400 V' range."""
    m = re.search(r"VDS\s*=\s*0\s*V?\s*(?:\.\.\.|to)\s*([0-9.]+)\s*V", printed)
    return float(m.group(1)) if m else None


def _read_from_database(device_id: str) -> Scalars:
    from aipe_devices.api import Database

    db = Database()
    dev = db.get_device(device_id)
    by_name: dict[str, list[dict]] = {}
    for rec in dev["records"]:
        by_name.setdefault(rec["name"], []).append(rec)

    def one(name: str) -> dict:
        recs = by_name[name]
        if name == "rds_on":
            # 25 degC case temperature, typical statistic, highest stated gate voltage.
            cands = []
            for r in recs:
                full = db.get_values(device_id, r["record_id"])
                cond = full["condition"]
                if full.get("statistic") == "typical" and "case_temperature" in cond:
                    if abs(cond["case_temperature"]["value"] - 298.15) < 0.5:
                        cands.append((cond.get("gate_voltage_on", {}).get("value", 0.0), full))
            cands.sort(key=lambda c: -c[0])
            return cands[0][1]
        assert len(recs) == 1, (name, len(recs))
        return db.get_values(device_id, recs[0]["record_id"])

    coss, eoss, coer, cotr, rds = (one(n) for n in ("coss", "Eoss", "co_er", "co_tr", "rds_on"))
    notes: list[str] = []
    printed = {k: _printed(r["quality_flags"]) for k, r in
               (("coss", coss), ("Eoss", eoss), ("co_er", coer), ("co_tr", cotr))}
    r_er, r_tr = _range_upper(printed["co_er"]), _range_upper(printed["co_tr"])
    assert r_er is not None and r_er == r_tr, (printed["co_er"], printed["co_tr"])
    eoss_v = eoss["condition"]["drain_source_voltage"]["value"]
    if "drain_source_voltage" in coss["condition"]:
        coss_v = coss["condition"]["drain_source_voltage"]["value"]
    else:
        up = _range_upper(printed["coss"])
        assert up is not None, printed["coss"]
        coss_v = up
        notes.append(
            "C_oss bias is printed in the record's conditions_printed flag as a range and is not structured; "
            f"the checker takes the value as C_oss at the upper end of that range, {up:g} V."
        )
    return Scalars(
        device_id=device_id,
        coss_F=coss["value"], coss_at_V=coss_v,
        eoss_J=eoss["value"], eoss_at_V=eoss_v,
        co_er_F=coer["value"], co_tr_F=cotr["value"], co_range_V=r_er,
        rds_on_ohm=rds["value"],
        record_ids={k: r["record_id"] for k, r in
                    (("coss", coss), ("Eoss", eoss), ("co_er", coer), ("co_tr", cotr), ("rds_on", rds))},
        notes=notes,
    )


def load_scalars() -> tuple[dict[str, Scalars], str]:
    """Return ({'primary': Scalars, 'secondary': Scalars}, origin)."""
    if os.environ.get("AIPE_DEVICES_DATA"):
        out = {side: _read_from_database(dev) for side, dev in DEVICE_IDS.items()}
        RESULTS.mkdir(parents=True, exist_ok=True)
        payload = {
            "what": "Device scalars used by the checker's circuit simulation; read through aipe_devices at run "
                    "time (typical values, 25 degC). The database marks the manufacturer source of these "
                    "records with rights status 'source_terms_restrict_reuse_no_consent' and the linked AIPE "
                    "record with 'not_established' (use for own engineering work, cite the source, do not "
                    "republish as a dataset). Only these scalars are stored, with their record ids; no curve "
                    "or table.",
            "source": DATABASE,
            "devices": {side: asdict(s) for side, s in out.items()},
        }
        SCALARS_JSON.write_text(json.dumps(payload, indent=2) + "\n")
        return out, "aipe_devices (AIPE_DEVICES_DATA set)"
    payload = json.loads(SCALARS_JSON.read_text())
    return {side: Scalars(**d) for side, d in payload["devices"].items()}, f"file {SCALARS_JSON.name}"


@dataclass(frozen=True)
class CossModel:
    c_inf: float
    c_a: float
    v_a: float
    c_b: float
    v_b: float

    def c(self, v):
        v = np.asarray(v, dtype=float)
        return self.c_inf + self.c_a * np.exp(-v / self.v_a) + self.c_b * np.exp(-v / self.v_b)

    def q(self, v):
        v = np.asarray(v, dtype=float)
        return (self.c_inf * v + self.c_a * self.v_a * (1 - np.exp(-v / self.v_a))
                + self.c_b * self.v_b * (1 - np.exp(-v / self.v_b)))

    def e(self, v):
        v = np.asarray(v, dtype=float)
        out = self.c_inf * v * v / 2
        for ck, vk in ((self.c_a, self.v_a), (self.c_b, self.v_b)):
            out = out + ck * vk * vk * (1 - np.exp(-v / vk) * (1 + v / vk))
        return out

    def spice_q_nonlinear_scaled(self, vexpr: str, scale: float) -> str:
        """ngspice expression for scale * (Q(v) - C_inf v), the two exponential terms.

        The constant term C_inf is placed in the netlist as an ordinary linear capacitor, so the sum of both
        elements is Q(v). The argument of exp is limited for v < -20 V (never reached; the diode clamps).
        """
        vl = f"max({vexpr},-20)"
        return (f"{scale * self.c_a * self.v_a:.10g}*(1-exp(-({vl})/{self.v_a:.10g}))"
                f"+{scale * self.c_b * self.v_b:.10g}*(1-exp(-({vl})/{self.v_b:.10g}))")

    def q_nonlinear(self, v):
        return self.q(v) - self.c_inf * np.asarray(v, dtype=float)


def fit(s: Scalars, ratio: float = SHAPE_RATIO) -> tuple[CossModel, dict]:
    targets = {
        "coss": (s.coss_F, s.coss_at_V),
        "eoss": (s.eoss_J, s.eoss_at_V),
        "e_from_co_er": (0.5 * s.co_er_F * s.co_range_V ** 2, s.co_range_V),
        "q_from_co_tr": (s.co_tr_F * s.co_range_V, s.co_range_V),
    }

    def model(x):
        ci, ca, va, cb = np.exp(x)
        return CossModel(ci, ca, va, cb, ratio * va)

    def residual(x):
        m = model(x)
        return [
            float(m.c(targets["coss"][1])) / targets["coss"][0] - 1,
            float(m.e(targets["eoss"][1])) / targets["eoss"][0] - 1,
            float(m.e(targets["e_from_co_er"][1])) / targets["e_from_co_er"][0] - 1,
            float(m.q(targets["q_from_co_tr"][1])) / targets["q_from_co_tr"][0] - 1,
        ]

    # Deterministic starts, tried in this order; the first one that meets all four scalars is used. Constant
    # term slightly below C_oss, fast term 10 x C_oss decaying over a fraction of the range, slow term 2 x C_oss.
    sol = None
    for frac in (0.02, 0.05, 0.1, 0.01):
        x0 = np.log([0.9 * s.coss_F, 10 * s.coss_F, frac * s.co_range_V, 2 * s.coss_F])
        sol = least_squares(residual, x0, xtol=1e-15, ftol=1e-15, gtol=1e-15)
        if max(abs(r) for r in residual(sol.x)) < 1e-9:
            break
    m = model(sol.x)
    res = residual(sol.x)
    report = {
        "family": "C(v) = C_inf + C_a exp(-v/V_a) + C_b exp(-v/V_b), V_b = ratio * V_a",
        "ratio": ratio,
        "parameters": asdict(m),
        "c_at_0V_F": float(m.c(0.0)),
        "relative_error_vs_scalars": dict(zip(targets.keys(), (float(r) for r in res))),
        "max_abs_relative_error": float(max(abs(r) for r in res)),
        "q_at_range_C": float(m.q(s.co_range_V)),
        "e_at_range_J": float(m.e(s.co_range_V)),
    }
    assert report["max_abs_relative_error"] < 1e-6, report
    assert min(m.c_inf, m.c_a, m.c_b) > 0
    return m, report


if __name__ == "__main__":
    sc, origin = load_scalars()
    print(origin)
    for side, s in sc.items():
        print(side, s)
        print(json.dumps(fit(s)[1], indent=1))
