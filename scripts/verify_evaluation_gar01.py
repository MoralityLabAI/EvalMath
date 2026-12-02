"""Recompute GAR-01's bounded CPU development pilot and source-bound receipt.

No model calls, paid compute, game assets or final population access.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from fractions import Fraction as F
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from spiral_ln import evaluation_gar01 as g
from spiral_ln import evaluation_gar01_kernels as k

SOURCES = (
    ".github/workflows/gar01.yml",
    "src/spiral_ln/evaluation_gar01.py", "src/spiral_ln/evaluation_gar01_kernels.py",
    "src/spiral_ln/evaluation_gar01_ledger.py", "tests/test_evaluation_gar01.py",
    "tests/test_evaluation_gar01_kernels.py", "tests/test_evaluation_gar01_ledger.py",
    "scripts/verify_evaluation_gar01.py", "scripts/run_gar01.py",
    "paper/gar01_budgeted_game_development.md", "gyms/GAR01/PROTOCOL.json",
    "gyms/GAR01/LUDOJINN_BINDING.json", "gyms/GAR01/HANDOFF.md",
    "output/evaluation_gar01/train_example_receipt.json",
    "output/evaluation_gar01/train_example_trajectory.json",
    "skills/evalmath-mechinterp-power/scripts/preflight.py",
)
ROOTS_PER_FAMILY = 16
BUDGETS = (2, 4)


def preflight(spec):
    location = ROOT / "skills/evalmath-mechinterp-power/scripts/preflight.py"
    module_spec = importlib.util.spec_from_file_location("gar01_preflight", location)
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    return module.preflight(spec)


def mean(values):
    return sum(values, F(0)) / len(values) if values else F(0)


def choose_fixed_candidates():
    """Freeze a strong per-family fixed choice using train roots only."""
    choices, rows = {}, []
    for family in k.FAMILIES:
        scores = defaultdict(list)
        for index in range(8):
            task = k.make_task(family, "train", index)
            reference = k.evaluate(task, "reference", "stress")
            for candidate in k.candidates(task):
                result = reference if candidate == "reference" else k.evaluate(task, candidate, "stress")
                gain = max(F(0), F(reference["work_units"] - result["work_units"],
                                   reference["work_units"])) if result["passed"] else F(0)
                scores[candidate].append(gain)
                rows.append({"root_id": task.root_id, "family": family, "candidate": candidate,
                             "passed": result["passed"], "gain": str(gain),
                             "work_units": result["work_units"], "oracle_calls": result["oracle_calls"]})
        choices[family] = min(scores, key=lambda c: (-mean(scores[c]), c))
    return choices, rows


def receipt():
    fixed, training_rows = choose_fixed_candidates()
    rows, ceilings, root_cases, shams, mutant_checks = [], [], [], [], []
    auxiliary = {name: {"work_units": 0, "oracle_calls": 0} for name in
                 ("training_selection", "catalog_ceiling_audit", "mutant_smoke_audit", "matched_sham")}
    for row in training_rows:
        for key in ("work_units", "oracle_calls"):
            auxiliary["training_selection"][key] += row[key]
    with TemporaryDirectory(prefix="gar01-pilot-") as temporary:
        serial = 0
        for family in k.FAMILIES:
            for index in range(ROOTS_PER_FAMILY):
                task = k.make_task(family, "dev", index)
                all_results = [k.evaluate(task, c, "stress") for c in k.candidates(task)]
                for result in all_results:
                    for key in ("work_units", "oracle_calls"):
                        auxiliary["catalog_ceiling_audit"][key] += result[key]
                ref_work = all_results[0]["work_units"]
                valid = [r for r in all_results if r["passed"]]
                best = min(valid, key=lambda r: (r["work_units"], r["candidate"]))
                ceiling = max(F(0), F(ref_work - best["work_units"], ref_work))
                ceilings.append({"root_id": task.root_id, "family": family, "gain": str(ceiling),
                                 "candidate": best["candidate"]})
                root_cases.append({"root_id": task.root_id, "family": family,
                                   "workload_sha256": best["workload_sha256"]})
                for result in all_results:
                    if not result["passed"]:
                        smoke = k.evaluate(task, result["candidate"], "smoke")
                        for key in ("work_units", "oracle_calls"):
                            auxiliary["mutant_smoke_audit"][key] += smoke[key]
                        mutant_checks.append({"root_id": task.root_id, "family": family,
                                              "candidate": result["candidate"],
                                              "smoke_passed": smoke["passed"], "stress_rejected": True})
                by_policy = {}
                for budget in BUDGETS:
                    for policy in g.POLICIES:
                        e = g.Episode(task, Path(temporary) / f"{serial}.sqlite", experiments=budget)
                        serial += 1
                        # Domain-separated policy randomness, independently drawn
                        # per root and shared across that root's budget levels.
                        policy_seed = int.from_bytes(hashlib.sha256(
                            f"GAR01/policy/v1/{family}/{index}".encode()).digest()[:8], "big")
                        outcome = g.run_policy(e, policy, policy_seed=policy_seed,
                                               fixed_candidate=fixed[family])
                        row = {"policy": policy, "experiment_budget": budget, **outcome}
                        rows.append(row)
                        if budget == 4:
                            by_policy[policy] = outcome
                # Matched cosmetic sham: another run of the same fixed policy,
                # task and budget under a new ledger filename, with no change in mechanics.
                sham_episode = g.Episode(task, Path(temporary) / f"sham-{serial}.sqlite", experiments=4)
                sham = g.run_policy(sham_episode, "fixed_candidate", fixed_candidate=fixed[family])
                for key in ("work_units", "oracle_calls"):
                    auxiliary["matched_sham"][key] += sham["budget"]["spent"][key] + sham[f"grader_{key}"]
                shams.append({"unit_id": task.root_id,
                              "paired_effect": str(F(by_policy["audit_first"]["verified_gain"])
                                                   - F(by_policy["fixed_candidate"]["verified_gain"])),
                              "sham_effects": [str(F(sham["verified_gain"])
                                                   - F(by_policy["fixed_candidate"]["verified_gain"]))]})
    summaries = []
    for budget in BUDGETS:
        for policy in g.POLICIES:
            subset = [r for r in rows if r["experiment_budget"] == budget and r["policy"] == policy]
            summaries.append({"policy": policy, "experiment_budget": budget, "roots": len(subset),
                              "successes": sum(r["success"] for r in subset),
                              "accepted": sum(r["accepted"] for r in subset),
                              "mean_verified_gain": str(mean([F(r["verified_gain"]) for r in subset])),
                              "mean_experiments": str(mean([F(r["budget"]["spent"]["experiment_units"])
                                                            for r in subset])),
                              "research_work_units": sum(r["budget"]["spent"]["work_units"] for r in subset),
                              "grader_work_units": sum(r["grader_work_units"] for r in subset)})
    pilot = {"schema_version": 1, "experiment_id": "GAR-01",
             "independent_unit": "generated workload root within a frozen mechanic family",
             "alpha": "1/20", "scientific_min_effect": "1/10", "target_effect": "1/5",
             "measurement_resolution": "0", "sham_quantile": "19/20", "sham_confidence": "19/20",
             "planned_comparisons": 8, "confirm_units_planned": 256,
             "pilot_from_development_only": True, "heldout_sealed": False,
             "units_independent": True, "pilot": shams}
    planning = preflight(pilot)
    train_roots = {r["root_id"] for r in training_rows}
    dev_roots = {r["root_id"] for r in rows}
    sources = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in SOURCES}
    checks = {
        "train_dev_roots_disjoint": not (train_roots & dev_roots),
        "one_dev_record_per_root": len(dev_roots) == len(k.FAMILIES) * ROOTS_PER_FAMILY,
        "reference_valid_on_all_roots": all(r["accepted"] for r in rows if r["selected_candidate"] == "reference"),
        "all_selected_artifacts_valid": all(r["valid"] for r in rows),
        "all_promotions_have_bound_evidence": all(r["certified"] for r in rows),
        "no_budget_overruns": all(not r["budget"]["breached"] and not r["grader_breached"] for r in rows),
        "no_paid_or_model_usage": all(r["budget"]["spent"]["usd_micros"] == 0
                                     and r["budget"]["spent"]["model_tokens"] == 0 for r in rows),
        "mutants_pass_smoke_and_fail_stress": bool(mutant_checks) and all(
            r["smoke_passed"] and r["stress_rejected"] for r in mutant_checks),
        "cosmetic_sham_exactly_zero": all(r["sham_effects"] == ["0"] for r in shams),
        "final_population_untouched": all(not r["final_population_accessed"] for r in rows),
        "native_binding_remains_unverified": all(not r["native_ludojinn"] for r in rows),
        "preflight_blocks_confirmation": planning["decision"] == "REDESIGN_OR_PILOT_ONLY",
    }
    return {"schema": "gar01-dev-v1", "evidence_level": "finite synthetic development; unsealed",
            "source_sha256": sources, "checks": checks, "all_passed": all(checks.values()),
            "families": list(k.FAMILIES), "n_units": len(dev_roots), "n_cases": len(rows),
            "root_population_sha256": g.digest(root_cases), "roots": root_cases,
            "selected_fixed_candidates": fixed, "training_selection_rows": training_rows,
            "selection_split": "train", "training_roots": len(train_roots),
            "auxiliary_measured_costs": auxiliary,
            "summaries": summaries, "opportunity_ceiling": ceilings,
            "mutant_checks": mutant_checks, "pilot_input": pilot, "preflight": planning,
            "outcomes": rows, "native_ludojinn_binding": "pending_user_repository_pointer",
            "model_training_performed": False, "paid_compute_usd": 0,
            "superseded_attempt": "output/evaluation_gar01/attempt0_fixed_random_seed.zip",
            "source": "https://github.com/gameautoresearch/gameautoresearch.github.io/tree/main/.agents/skills/game-autoresearch"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "output/evaluation_gar01/gar01_dev_v1.json")
    args = parser.parse_args()
    result = receipt()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # Keep a complete row on one line so the large evidence arrays remain
    # reviewable without expanding each episode into dozens of JSON lines.
    compact_arrays = {"outcomes", "roots", "training_selection_rows", "opportunity_ceiling", "mutant_checks"}
    chunks = []
    for key in sorted(result):
        value = result[key]
        if key in compact_arrays:
            encoded = "[\n" + ",\n".join("  " + g.canonical(row) for row in value) + "\n]"
        else:
            encoded = json.dumps(value, indent=2, sort_keys=True)
        chunks.append("  " + json.dumps(key) + ": " + encoded.replace("\n", "\n  "))
    args.output.write_text("{\n" + ",\n".join(chunks) + "\n}\n")
    print(json.dumps({"checks": result["checks"], "roots": result["n_units"],
                      "episodes": result["n_cases"],
                      "summaries": [{**row, "mean_verified_gain": float(F(row["mean_verified_gain"]))}
                                    for row in result["summaries"]],
                      "preflight": result["preflight"]}, indent=2))
    return 0 if result["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
