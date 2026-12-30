"""Signed, bounded-root planning extension; the existing preflight remains authoritative.

This explicit entry point preserves both historical direction vocabularies without
changing the source-pinned base planner or post-run confirm.py. It may add an FSI
blocking reason; it cannot authorize confirmation or remove any directed base gate.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from decimal import Decimal, ROUND_FLOOR, localcontext
from fractions import Fraction
import importlib.util
import json
from pathlib import Path

_BASE_PATH = Path(__file__).with_name("preflight.py")
_spec = importlib.util.spec_from_file_location("evalmath_base_preflight", _BASE_PATH)
assert _spec is not None and _spec.loader is not None
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)


def resolution(target, floor, alpha, comparisons, planned_roots):
    """Strict one-sided Hoeffding planning: target - sqrt(2 log(m/alpha)/n) > floor.

    Root effects have support [-1,1]. Scale [-2,2] interactions before calling.
    Decimal arithmetic is numerical planning, not a proof or a power estimate.
    """
    with localcontext() as ctx:
        ctx.prec = 80
        def dec(x):
            return Decimal(x.numerator) / Decimal(x.denominator)

        log_factor = 2 * (Decimal(comparisons) / dec(alpha)).ln()
        gap = target - floor
        radius = (log_factor / Decimal(planned_roots)).sqrt()
        cutoff = log_factor / dec(gap)**2 if gap > 0 else None
        required = max(2, int(cutoff.to_integral_value(rounding=ROUND_FLOOR)) + 1) if cutoff is not None else None
        resolves = required is not None and planned_roots >= required
        return {"root_effect_support": "[-1,1]", "minimum_roots_at_target": required,
                "planned_roots": planned_roots, "planned_root_bound_radius": float(radius),
                "lower_bound_if_mean_equals_target": float(dec(target) - radius),
                "minimum_effect_for_planned_roots": float(dec(floor) + radius),
                "target_resolves_floor_at_planned_roots": resolves,
                "interpretation": "Prespecified effect-floor resolution, not final confirmation or 80%-power."}


def preflight(spec):
    direction = spec.get("effect_direction", "positive")
    if direction not in ("increase", "decrease", "positive", "negative"):
        raise ValueError("effect_direction must be increase/decrease or positive/negative")
    flags = [spec.get(key, False) for key in ("enforce_fsi01_floor", "require_final_fsi_gate")]
    if any(type(x) is not bool for x in flags):
        raise ValueError("both FSI-01 flags must be boolean")
    enforce = any(flags)
    directed = deepcopy(spec)
    negative = direction in ("decrease", "negative")
    raw = []
    for row in directed.get("pilot", []):
        effect = base.fraction(row.get("paired_effect"), "paired_effect", True)
        raw.append(effect)
        row["paired_effect"] = str(-effect if negative else effect)
    out = base.preflight(directed)
    assert out["confirmation_authorized"] is False
    out["base_planning_verdict"] = out["verdict"]
    out["base_planning_reasons"] = list(out["reasons"])
    # Recompute the exact rational floor using the same base planner components.
    shams = [max(abs(base.fraction(x, "sham", True)) for x in row["sham_effects"])
             for row in directed["pilot"]]
    floor, _ = base.upper_quantile(shams, base.fraction(spec["sham_quantile"], "q"),
                                   base.fraction(spec["sham_confidence"], "confidence"))
    if spec.get("external_sham_floor") is not None:
        floor = max(floor or Fraction(0), base.fraction(spec["external_sham_floor"], "external_sham_floor"))
    variation = max(base.fraction(spec["scientific_min_effect"], "min_effect"),
                    base.fraction(spec["measurement_resolution"], "resolution"), floor or Fraction(0))
    alpha = base.fraction(spec["alpha"], "alpha")
    args = dict(floor=variation, alpha=alpha, comparisons=spec["planned_comparisons"],
                planned_roots=spec["confirm_units_planned"])
    gate = resolution(base.fraction(spec["target_effect"], "target_effect"), **args)
    observed = sum(raw, Fraction(0)) / len(raw) * (-1 if negative else 1)
    sensitivity = resolution(observed, **args)
    gate["development_only_observed_mean_lower_bound"] = sensitivity["lower_bound_if_mean_equals_target"]
    out.update(effect_direction=direction, raw_mean_pilot_effect=float(sum(raw, Fraction(0))/len(raw)),
               direction_adjusted_mean_pilot_effect=float(observed),
               fsi01_rule_required_for_readiness=enforce, fsi01_final_effect_floor_resolution=gate,
               fsi01_roots_at_observed_pilot_mean_for_effect_floor_resolution=sensitivity["minimum_roots_at_target"])
    if enforce and not gate["target_resolves_floor_at_planned_roots"]:
        out["reasons"].append("fsi01_target_effect_floor_underresolved")
        # Preserve a more specific blocking base diagnosis; otherwise advertise
        # the additional root deficit. Never loosen the base decision.
        if not out["base_planning_reasons"]:
            out["verdict"] = "ADD_FRESH_ROOTS"
            out["next_action"] = "Plan sufficient independent roots for the prespecified strict FSI-01 effect floor."
            out["compute_allocation_verdict"] = "ADD_FRESH_ROOTS"
            out["compute_allocation_reason"] = "fsi01_target_effect_floor_underresolved"
        out["decision"] = "REDESIGN_OR_PILOT_ONLY"
        out["statistical_gate"] = "BLOCKED"
    out["confirmation_authorized"] = False
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    report = preflight(json.loads(args.pilot.read_text()))
    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload)
    else:
        print(payload, end="")
    return 2 if args.strict and report["decision"] != "READY_FOR_CONFIRMATION" else 0


if __name__ == "__main__":
    raise SystemExit(main())
