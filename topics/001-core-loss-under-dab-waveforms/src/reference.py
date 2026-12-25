"""Reference R: the measured table itself, read at an arbitrary operating point by local regression.

ln Pv = c0 + c1 ln f + c2 ln B over rows of the same waveform class and duty, temperature set point and
|H_dc| <= 2 A/m, f within a factor 1.3 and B within a factor 1.25 of the target. Used only where the rows
bracket the target in f and B and number at least 8. No extrapolation in f, B or dwell; above the highest
measured temperature the value at that temperature is returned and flagged.
"""
from __future__ import annotations

import numpy as np

from common import ZERO_BIAS

F_WINDOW, B_WINDOW, MIN_ROWS = 1.3, 1.25, 8
DWELL_CLASS = {0.0: "triangular 50 %", 0.2: "trapezoidal dwell 0.2", 0.4: "trapezoidal dwell 0.4",
               0.6: "trapezoidal dwell 0.6", 0.8: "trapezoidal dwell 0.8"}


class Reference:
    def __init__(self, table, h_low: float = -ZERO_BIAS, h_high: float = ZERO_BIAS):
        d = table[(table.H >= h_low) & (table.H <= h_high) & table.dab]
        self.groups = {key: (g.f.values, g.B.values, g.P.values) for key, g in d.groupby(["wclass", "T"])}
        self.temperatures = sorted({t for _, t in self.groups})
        self._cache: dict = {}

    def local(self, wclass: str, T: int, f: float, B: float) -> dict:
        key = (wclass, T, round(f, 3), round(B, 9))
        if key in self._cache:
            return self._cache[key]
        out = {"covered": False, "Pv": float("nan"), "rms_ln": float("nan"), "n": 0, "reason": ""}
        if (wclass, T) not in self.groups:
            out["reason"] = f"no rows for {wclass} at {T} degC"
        else:
            ff, bb, pp = self.groups[(wclass, T)]
            m = (ff >= f / F_WINDOW) & (ff <= f * F_WINDOW) & (bb >= B / B_WINDOW) & (bb <= B * B_WINDOW)
            out["n"] = int(m.sum())
            if m.sum() < MIN_ROWS:
                out["reason"] = f"{int(m.sum())} rows in the window (< {MIN_ROWS})"
            elif not (ff[m].min() <= f <= ff[m].max() and bb[m].min() <= B <= bb[m].max()):
                out["reason"] = "rows do not bracket the point"
            else:
                A = np.column_stack([np.ones(m.sum()), np.log(ff[m] / f), np.log(bb[m] / B)])
                coef, *_ = np.linalg.lstsq(A, np.log(pp[m]), rcond=None)
                res = np.log(pp[m]) - A @ coef
                out.update(covered=True, Pv=float(np.exp(coef[0])), rms_ln=float(np.sqrt(np.sum(res ** 2) / max(m.sum() - 3, 1))),
                           slope_f=float(coef[1]), slope_B=float(coef[2]))
        self._cache[key] = out
        return out

    def _at_T(self, T: int, f: float, B: float, dwell: float) -> dict:
        grid = sorted(DWELL_CLASS)
        if dwell < -1e-9 or dwell > grid[-1] + 1e-9:
            return {"covered": False, "Pv": float("nan"), "rms_ln": float("nan"), "reason": "dwell fraction outside the table"}
        lo = max(g for g in grid if g <= dwell + 1e-9)
        hi = min(g for g in grid if g >= dwell - 1e-9)
        a = self.local(DWELL_CLASS[lo], T, f, B)
        if hi == lo:
            return dict(a)
        b = self.local(DWELL_CLASS[hi], T, f, B)
        w = (dwell - lo) / (hi - lo)
        if not (a["covered"] and b["covered"]):
            return {"covered": False, "Pv": float("nan"), "rms_ln": float("nan"), "reason": a["reason"] or b["reason"]}
        return {"covered": True, "Pv": (1 - w) * a["Pv"] + w * b["Pv"], "rms_ln": max(a["rms_ln"], b["rms_ln"]),
                "n": min(a["n"], b["n"]), "reason": ""}

    def at(self, f: float, B: float, T_C: float, dwell: float = 0.0) -> dict:
        ts = self.temperatures
        clamped = T_C > ts[-1] + 1e-6 or T_C < ts[0] - 1e-6
        T = min(max(T_C, ts[0]), ts[-1])
        lo = max(t for t in ts if t <= T + 1e-9)
        hi = min(t for t in ts if t >= T - 1e-9)
        a = self._at_T(lo, f, B, dwell)
        if hi != lo:
            b = self._at_T(hi, f, B, dwell)
            w = (T - lo) / (hi - lo)
            if a["covered"] and b["covered"]:
                a = {"covered": True, "Pv": (1 - w) * a["Pv"] + w * b["Pv"], "rms_ln": max(a["rms_ln"], b["rms_ln"]), "reason": ""}
            else:
                a = {"covered": False, "Pv": float("nan"), "rms_ln": float("nan"), "reason": a["reason"] or b["reason"]}
        a["clamped"] = bool(clamped)
        return a
