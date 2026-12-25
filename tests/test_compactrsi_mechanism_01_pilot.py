"""Tests for the PI cross-branch CPU pilot (COMPACTRSI-MECHANISM-01)."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
PILOT_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_01"
SUMMARY_PATH = PILOT_DIR / "pilot_summary.json"
MANIFEST_PATH = PILOT_DIR / "pilot_manifest.json"
RUNNER_PATH = PILOT_DIR / "run_pilot.py"

LOCAL_PATH_RE = re.compile(r"(?:C:\\Users\\|C:/Users/|/Users/patri|OneDrive\\Desktop\\hug\.txt|ghp_|hf_)")


def _load_runner():
    spec = importlib.util.spec_from_file_location("compactrsi_pilot_runner", RUNNER_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_committed_pilot_receipt_and_manifest_integrity() -> None:
    assert SUMMARY_PATH.is_file()
    assert MANIFEST_PATH.is_file()

    raw_summary = SUMMARY_PATH.read_bytes()
    raw_manifest = MANIFEST_PATH.read_bytes()
    # Scrubbing guard: zero local paths or secrets
    assert not LOCAL_PATH_RE.search(raw_summary.decode("utf-8"))
    assert not LOCAL_PATH_RE.search(raw_manifest.decode("utf-8"))

    summary = json.loads(raw_summary.decode("utf-8"))
    manifest = json.loads(raw_manifest.decode("utf-8"))

    assert summary["schema"] == "EvalMath/compactrsi-mechanism-01-pilot/v1"
    assert summary["shared_bundle_schema_version"] == "compactrsi.mechanism_01.v1"
    assert summary["total_bundles_validated"] == 818
    assert summary["compute_policy"]["gpu_spend_usd"] == 0.0
    assert summary["compute_policy"]["llm_api_calls"] == 0
    assert summary["compute_policy"]["neural_training_steps"] == 0

    expected_entry = manifest["files"]["experiments/compactrsi_mechanism_01/pilot_summary.json"]
    actual_sha = hashlib.sha256(raw_summary).hexdigest()
    if actual_sha != expected_entry["sha256"] and b"\r\n" in raw_summary:
        actual_sha = hashlib.sha256(raw_summary.replace(b"\r\n", b"\n")).hexdigest()
    assert actual_sha == expected_entry["sha256"]
    assert manifest["summary_sha256"] == summary["summary_sha256"]


def test_pilot_scientific_invariants_across_north_west_and_evalmath() -> None:
    summary = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))

    # North ConstellationBench confirm invariants
    north_c = summary["north_constellationbench"]["confirm"]
    assert north_c["n_bundles"] == 300
    assert north_c["budget_matched"] is True
    assert north_c["root_independence_passed"] is True
    assert north_c["exploratory_nondominated"] == ["fixed_workflow", "mechanism_governed"]
    assert north_c["release_decision"] == "HOLD"
    assert len(north_c["mechanism_governed_residual_floor_failures"]) == 1
    assert "mechanism_governed__vs__homogeneous_agents" in north_c["certified_dominances"]
    assert "mechanism_governed__vs__specialized_parties" in north_c["certified_dominances"]
    assert "fixed_workflow__vs__homogeneous_agents" in north_c["certified_dominances"]
    assert "fixed_workflow__vs__specialized_parties" in north_c["certified_dominances"]
    assert len(north_c["inversions"]) >= 1

    # West AnnotationBench confirm invariants
    west_c = summary["west_annotationbench"]["confirm"]
    assert west_c["n_bundles"] == 240
    assert west_c["budget_matched"] is True
    assert west_c["root_independence_passed"] is True
    assert west_c["release_decision"] == "ADMISSIBLE_FRONTIER_AVAILABLE"
    assert west_c["admissible_nondominated"] == [
        "fixed_provenance_workflow",
        "mechanism_provenance_steward",
    ]
    assert set(west_c["exploratory_nondominated"]) > set(west_c["admissible_nondominated"])
    assert len(west_c["inversions"]) >= 1

    # EvalMath exact rational witnesses
    em = summary["evalmath_exact_witnesses"]
    assert len(em["counterexamples"]) == 4
    assert em["mam02_local_vs_global_ABD"]["A_status"] == "local_pareto_maximal"
    assert em["mam02_local_vs_global_ABD"]["global_nondominated"] == ["D"]
    assert em["practical_noninferiority_cycle"]["has_cycle"] is True
    assert em["practical_noninferiority_cycle"]["is_transitive"] is False

    # Deterministic workflow outperforms learned coordination on specific frozen confirm slices
    by_slice = {(r["branch"], r["slice"]): r for r in summary["deterministic_vs_learned_synthesis"]}
    north_ood = by_slice[("north", "confirm::shifted_ood_conflict")]
    assert north_ood["det_strictly_dominates_learned_point"] is True
    assert north_ood["det_U"] - north_ood["learned_U"] > 0.50

    north_clear = by_slice[("north", "confirm::clear_deterministic")]
    assert north_clear["det_wins_on_cost"] is True

    north_handoff = by_slice[("north", "confirm::handoff_stress")]
    assert north_handoff["det_strictly_dominates_learned_point"] is True

    west_overall = by_slice[("west", "confirm_overall")]
    assert west_overall["det_U"] - west_overall["learned_U"] > 0.80
    assert west_overall["det_wins_on_hard_floors"] is True


def test_cross_branch_replay_determinism_when_sibling_fixtures_present(tmp_path: Path) -> None:
    north_dir = Path(
        os.environ.get(
            "NORTH_FIXTURES_DIR",
            str(
                REPO_ROOT.parent
                / "HybridTRMLDT-mechanism-01-north"
                / "environments"
                / "LoopedModelConstellationBench"
                / "fixtures"
                / "compactrsi_mechanism_01"
            ),
        )
    )
    west_dir = Path(
        os.environ.get(
            "WEST_FIXTURES_DIR",
            str(
                REPO_ROOT.parent
                / "DataGoblin-mechanism-01-west"
                / "fixtures"
                / "compactrsi_mechanism_01"
            ),
        )
    )
    if not (north_dir.is_dir() and west_dir.is_dir()):
        pytest.skip("Sibling North/West fixtures not checked out in standalone CI")

    runner = _load_runner()
    replayed = runner.run_cross_branch_pilot(
        north_fixtures_dir=north_dir,
        west_fixtures_dir=west_dir,
        evalmath_fixtures_dir=REPO_ROOT / "fixtures" / "compactrsi_mechanism_01",
        out_dir=tmp_path,
        bootstrap_resamples=2048,
    )
    committed = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    assert replayed["summary_sha256"] == committed["summary_sha256"]
    assert (tmp_path / "pilot_summary.json").read_bytes() == SUMMARY_PATH.read_bytes().replace(
        b"\r\n", b"\n"
    )
