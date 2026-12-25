"""Rerun the reference transformer design, with the tool's loss model or with measured loss.

Chain: AIPE Electrical Design (analytical single-phase-shift model) -> Component Stress document ->
AIPE Magnetics Design ``design_transformer_from_waveforms``. The other inputs are those of the published
record (AIPE-Workflows examples/dab-10kw, task magnetics-transformer-design).
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np

SPEC = {"v1": 800.0, "v2": 400.0, "n": 2.0, "f": 100e3, "L": 35e-6, "P": 10e3}

# inputs of the published record that are not the excitation (units as the API takes them)
PUBLISHED_INPUTS = {
    "frequency": {"value": 100e3, "unit": "Hz"},
    "turns_ratio_target": 2.0,
    "turns_ratio_tolerance": 0.05,
    "series_inductance_total": {"value": 35e-6, "unit": "H"},
    "material_offer_policy": "catalogue",
    "flux_limit": {"mode": "fraction_of_saturation", "fraction": 0.7},
    "loss_density_target": {"value": 300000.0, "unit": "W/m^3"},
    "windings": {
        "conductors": ["litz"],
        "litz_strand_diameters": [{"value": 0.0001, "unit": "m"}],
        "foil_thicknesses": [{"value": 0.0001, "unit": "m"}, {"value": 0.0002, "unit": "m"}],
        "current_densities": [{"value": 4000000.0, "unit": "A/m^2"}],
        "arrangements": ["P-S", "P-S-P"],
        "max_window_fill": 0.45,
        "max_current_density": {"value": 6000000.0, "unit": "A/m^2"},
    },
    "thermal": {"cooling": "forced", "ambient": {"value": 313.15, "unit": "K"}, "radiation": True, "emissivity": 0.9,
                "max_winding_hotspot": {"value": 393.15, "unit": "K"}, "max_core_hotspot": {"value": 383.15, "unit": "K"}},
    "isolation": {"creepage_margin": {"value": 0.0, "unit": "m"}, "interwinding_insulation": {"value": 0.0002, "unit": "m"}},
    "turn_steps": 4, "harmonics": 41, "max_candidates": 12, "policy": "warn", "data_source": "catalogue",
    "tolerance_rule": "midpoint", "loss_model_preference": "published", "screen_keep": 30,
}


def component_stress(v2: float = SPEC["v2"], power: float = SPEC["P"], v1: float = SPEC["v1"]) -> dict:
    """Component Stress document of one operating point from AIPE Electrical Design (CLI)."""
    exe = Path(sys.executable).parent / "aipe-electrical"
    out = subprocess.run([str(exe), "dab-sps", "stress", "--v1", str(v1), "--v2", str(v2), "--turns-ratio-np-ns", str(SPEC["n"]),
                          "--f-sw", str(SPEC["f"]), "--l-series-total", str(SPEC["L"]), "--power", str(power)],
                         check=True, capture_output=True, text=True).stdout
    return json.loads(out)


class MeasuredEvaluator:
    """Stands in for the tool's LossEvaluator: loss density from the measured-table reference R."""

    def __init__(self, reference, clamp_note: list):
        self.reference = reference
        self.notes = clamp_note

    def loss_density(self, frequency, flux_density_peak, temperature, shape, **_):
        from aipe_magnetics_design.engineering.loss_evaluator import LossEvaluation
        # the flux must be one rising and one falling ramp of equal duration with flat dwell in between
        # (a ramp may be split over the period boundary); anything else is not in the measured table
        seg = [(x, db) for x, db in shape.segments if x > 0]
        tol = 1e-6
        dwell = sum(x for x, db in seg if abs(db) <= tol)
        rise = sum(x for x, db in seg if db > tol)
        fall = sum(x for x, db in seg if db < -tol)
        slopes = [abs(db) / x for x, db in seg if abs(db) > tol]
        if abs(rise - fall) > 0.05 or max(slopes) / min(slopes) > 1.02:
            raise ValueError("the measured table holds symmetric triangular / flat trapezoidal flux only")
        peak = np.asarray(flux_density_peak, float)
        vals, warn = [], []
        for b in np.atleast_1d(peak):
            r = self.reference.at(frequency, float(b), temperature - 273.15, dwell)
            if not r["covered"]:
                warn.append(f"measured reference does not cover f={frequency:g} Hz, B={b:.3f} T: {r['reason']}")
            if r.get("clamped"):
                warn.append(f"temperature {temperature - 273.15:.0f} degC is outside the measured range: value at the nearest measured temperature used")
            vals.append(r["Pv"])
        self.notes.extend(warn)
        v = np.array(vals)
        return LossEvaluation(loss_density=v if peak.ndim else float(v[0]), sets=["measured-table-reference"], weights=[1.0],
                              model="manufacturer", temperature=temperature, interpolated=False, warnings=sorted(set(warn)))


def run_design(temperature_K: float, *, reference=None, v2: float = SPEC["v2"], materials=("N87",)) -> dict:
    """One design run. ``reference`` None: the tool as shipped. Otherwise N87 loss from the measured reference."""
    import aipe_magnetics_design.api as api
    from aipe_magnetics_design.design.transformers import waveform_informed as wi

    kwargs = dict(PUBLISHED_INPUTS, temperature={"value": temperature_K, "unit": "K"}, materials=list(materials),
                  waveforms={"kind": "component_stress", "document": component_stress(v2=v2), "slot": "magnetic.transformer"})
    notes: list = []
    original = wi.material_contexts
    if reference is not None:
        def patched(request, frequency, temperature):
            ctx = original(request, frequency, temperature)
            for m in ctx:
                if m.id.endswith("n87"):
                    m.evaluator = MeasuredEvaluator(reference, notes)
                    m.alternative = None
            return ctx
        wi.material_contexts = patched
    try:
        r = api.design_transformer_from_waveforms(**kwargs)
    finally:
        wi.material_contexts = original
    if r.status != "ok":
        raise RuntimeError([e.message for e in r.errors])
    sel = next(c for c in r.data["candidates"] if c["id"] == r.data["selected_candidate"])
    keep = ("id", "core_name", "turns", "arrangement", "flux_density_peak_T", "loss_density_W_per_m3", "core_loss_W",
            "copper_loss_W", "total_loss_W", "temperature_rise_K", "core_volume_m3", "feasible")
    def core_K(c):
        return c["thermal"]["temperatures_K"].get("core") if isinstance(c.get("thermal"), dict) and "temperatures_K" in c["thermal"] else None

    clamped = sorted({int(n.split()[1]) for n in notes if n.startswith("temperature ")})
    not_covered = sorted({n for n in notes if not n.startswith("temperature ")})
    notes = not_covered + ([f"some evaluations asked for {clamped[0]} to {clamped[-1]} degC, outside the measured range; the value at the "
                            "nearest measured temperature was used for them (see core_K of each candidate)"] if clamped else [])
    return {
        "temperature_K": temperature_K, "v2_V": v2, "loss_source": "tool iGSE (shipped sets)" if reference is None else "measured-table reference R",
        "selected": {k: sel[k] for k in keep},
        "core_K_selected": core_K(sel),
        "at_estimated_temperatures": sel["thermal"].get("losses_at_estimated_temperatures") if isinstance(sel.get("thermal"), dict) else None,
        "magnetising": {"inductance_H": sel["magnetising_inductance"]["reluctance_model_H"],
                        "effective_permeability": sel["magnetising_inductance"]["effective_permeability"],
                        "current_peak_A": sel["magnetising_current_peak_A"]},
        "ranking": [{**{k: c[k] for k in keep}, "core_K": core_K(c)} for c in r.data["candidates"]],
        "candidate_counts": r.data["candidate_counts"],
        "reference_notes": sorted(set(notes)),
        "tool_warnings": [str(w) for w in r.warnings][:20],
    }
