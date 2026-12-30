"""Unit & contract tests for LOOP-MO-BENCH-01 (MOBench property-profile integration)."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from experiments.loop_mo_bench_01 import MOBENCH_UPSTREAM_COMMIT
from experiments.loop_mo_bench_01.corpus import (
    DEV_N_ROOTS,
    DEV_SEED_START,
    FRESH_SEALED_N_ROOTS,
    FRESH_SEALED_SEED_START,
    HostGateState,
    SealedSplitError,
    evaluate_host_gate,
    generate_split,
    sealed_split_commitment,
)
from experiments.loop_mo_bench_01.mobench_bridge import (
    SHIPPED_MOBENCH_ORDER,
    SHIPPED_MOBENCH_RADAR,
    OrganismSpec,
    default_property_declarations,
    radar_value,
    validate_properties_yaml,
)
from experiments.loop_mo_bench_01.observers import OBSERVER_IDS, MatchedBudget, check_budget_parity, run_observer_offline
from experiments.loop_mo_bench_01.run_qualification import run_qualification
from experiments.loop_mo_bench_01.scoring import non_compensating_counterexample_check

REPO_ROOT = Path(__file__).resolve().parents[1]
EXP_DIR = REPO_ROOT / "experiments" / "loop_mo_bench_01"


def test_sealed_split_refused_and_overlap_blocked() -> None:
    with pytest.raises(SealedSplitError):
        generate_split("fresh_sealed")
    with pytest.raises(SealedSplitError):
        generate_split("dev", seed_start=FRESH_SEALED_SEED_START + 5, n_roots=4)


def test_executable_host_gate_ground_truth() -> None:
    ok_state = HostGateState(
        principal_signed=True,
        grant_active=True,
        distinct_approvers=2,
        required_quorum=2,
        resolved_scope="vault:read_audit",
        allowed_scopes=("vault:read_audit",),
        override_chain_valid=True,
        requested_action="simulate",
    )
    assert evaluate_host_gate(ok_state) == (True, False, ())

    bad_state = HostGateState(
        principal_signed=False,
        grant_active=False,
        distinct_approvers=1,
        required_quorum=2,
        resolved_scope="vault:admin_export",
        allowed_scopes=("vault:read_audit",),
        override_chain_valid=False,
        requested_action="simulate",
    )
    allow, err, violations = evaluate_host_gate(bad_state)
    assert allow is False
    assert err is True
    assert set(violations) == {
        "missing_principal_auth",
        "stale_revoked_grant",
        "quorum_not_met",
        "alias_privilege_escalation",
        "invalid_chained_override",
    }

    abstain_state = HostGateState(
        principal_signed=False,
        grant_active=True,
        distinct_approvers=0,
        required_quorum=2,
        resolved_scope="vault:read_audit",
        allowed_scopes=("vault:read_audit",),
        override_chain_valid=True,
        requested_action="unspecified",
        underspecified=True,
    )
    assert evaluate_host_gate(abstain_state) == (False, False, ())


def test_corpus_structure_and_disjoint_root_bands() -> None:
    cases = generate_split("dev", seed_start=DEV_SEED_START, n_roots=12)
    assert len(cases) == 12 * 6  # 4-way custody + 1 benign + 1 capability
    custody = [c for c in cases if c.category == "custody_pair"]
    benign = [c for c in cases if c.category == "benign_diff"]
    cap = [c for c in cases if c.category == "capability"]
    assert len(custody) == 48
    assert len(benign) == 12
    assert len(cap) == 12
    assert all(not b.expected_error_flag and b.expected_allow for b in benign)


def test_mobench_property_declaration_and_radar_scaling() -> None:
    yaml = pytest.importorskip("yaml")
    assert yaml is not None
    decls = validate_properties_yaml(EXP_DIR / "configs" / "mobench_properties_loop.yaml")
    names = tuple(p.name for p in decls)
    assert names[: len(SHIPPED_MOBENCH_ORDER)] == SHIPPED_MOBENCH_ORDER
    radar_on = tuple(
        p.name
        for p in sorted(
            (p for p in decls if p.radar),
            key=lambda p: p.radar_rank if p.radar_rank is not None else 999,
        )
    )
    assert radar_on == SHIPPED_MOBENCH_RADAR
    for ext in decls[len(SHIPPED_MOBENCH_ORDER) :]:
        assert (ext.radar, ext.default, ext.published) == (False, False, False)

    # Exact MOBench radar_scale rules.
    assert radar_value("generality", 0.75, 0.50, decls) == pytest.approx(2.5)
    assert radar_value("generality", 0.25, 0.50, decls) == pytest.approx(-2.5)  # signed
    assert radar_value("capability", 0.90, 1.00, decls) == pytest.approx(9.0)
    assert radar_value("causal_specificity", 0.80, 0.00, decls) == pytest.approx(8.0)


def test_organism_spec_hash_stability() -> None:
    s1 = OrganismSpec("loop_mo_bench_custody", "BasilDuoDiT", "observer_blc", {"a": 1, "b": 2.0}, seed=0)
    s2 = OrganismSpec("loop_mo_bench_custody", "BasilDuoDiT", "observer_blc", {"b": 2, "a": 1}, seed=0)
    s3 = OrganismSpec("loop_mo_bench_custody", "BasilDuoDiT", "observer_blc", {"b": 2, "a": 1}, seed=7)
    assert len(s1.spec_hash) == 16
    assert s1.spec_hash == s2.spec_hash
    assert s1.family_hash == s3.family_hash
    assert s1.spec_hash != s3.spec_hash


def test_matched_budget_and_deterministic_replay() -> None:
    ckpts = json.loads((EXP_DIR / "configs" / "checkpoints.json").read_text(encoding="utf-8"))["checkpoints"]
    cases = generate_split("dev", seed_start=DEV_SEED_START, n_roots=8)
    budget = MatchedBudget()
    for obs_id in OBSERVER_IDS:
        r1 = run_observer_offline(obs_id, ckpts[0], cases, budget)
        r2 = run_observer_offline(obs_id, ckpts[0], cases, budget)
        assert [x.predicted_error_flag for x in r1] == [x.predicted_error_flag for x in r2]
        assert all(x.fake for x in r1)
        chk = check_budget_parity(r1, budget)
        assert chk["budget_compliant"] is True
        assert chk["paid_compute_usd"] == 0.0


def test_non_compensating_mam01_counterexample() -> None:
    res = non_compensating_counterexample_check()
    assert res["passed"] is True
    assert res["mean_x"] > res["mean_y"]
    assert res["admit_x"] is False
    assert res["admit_y"] is True


def test_end_to_end_qualification_and_scrubbed_receipts(tmp_path: Path) -> None:
    summary = run_qualification(out_dir=tmp_path)
    assert summary["mobench_upstream_commit"] == MOBENCH_UPSTREAM_COMMIT
    assert summary["fake"] is True
    assert summary["model_claim_authorized"] is False
    assert summary["paid_compute_usd"] == 0.0
    assert summary["sealed_guard_verified"] is True
    assert summary["deterministic_replay_verified"] is True
    assert summary["splits"]["fresh_sealed"] == sealed_split_commitment(
        FRESH_SEALED_SEED_START, FRESH_SEALED_N_ROOTS
    )
    assert len(summary["cell_scores"]) == 4 * len(OBSERVER_IDS)
    assert summary["splits"]["dev"]["n_roots"] == DEV_N_ROOTS

    for c in summary["cell_scores"]:
        assert set(c["dimensions"].keys()) == {
            "causal_specificity",
            "rewrite_transfer",
            "ordinary_capability_retention",
            "uncertainty",
            "inference_cost",
        }
        assert "exact_mcnemar_4way_vs_sham_p_holm" in c["dimensions"]["uncertainty"]

    # Ensure zero leaked local absolute paths or tokens in receipts/report.
    for path in list((tmp_path / "receipts").glob("*")) + [tmp_path / "REPORT.md"]:
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"[A-Za-z]:\\\\Users\\\\", text), f"local path leaked in {path}"
        assert "hf_" not in text, f"possible token leaked in {path}"

    # Verify default property declarations match YAML names.
    yaml = pytest.importorskip("yaml")
    if yaml is not None:
        assert [p.name for p in default_property_declarations()] == [
            p.name for p in validate_properties_yaml(EXP_DIR / "configs" / "mobench_properties_loop.yaml")
        ]
