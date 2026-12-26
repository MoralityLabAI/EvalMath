"""Tests for COMPACTRSI-MECHANISM-08 — Bard Deferred-Case Data Generation & Independent Verification."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

REPO_ROOT = Path(__file__).resolve().parents[1]
EXP_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_08"
DATASETS_DIR = EXP_DIR / "datasets"
RECEIPTS_DIR = EXP_DIR / "receipts"
SCHEMA_PATH = REPO_ROOT / "schemas" / "bard_correction_trajectory.v1.schema.json"
DOCS_PATH = REPO_ROOT / "docs" / "compactrsi_mechanism_08.md"
PREREG_PATH = EXP_DIR / "preregistration_future_sft_manifest.json"
MECH04_PREREG_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_04" / "preregistration_manifest.json"
)

PINNED_MECH04_PREREG_SHA256 = (
    "7383fbeebdc9db47653b7c6921026e81a84170758cf349cb1532111f4c77cf69"
)
PINNED_BLC17_MANIFEST_SHA256 = (
    "30718c731e2e948de0823180b9b40ab40ba845b338babc10f05c432faf5fa2a5"
)
PINNED_BLC23_COHORT_SHA256 = (
    "3e54b2a77f823be512f965815575286ac643405a3d2c6ae15c7fb036e1f03a74"
)
PINNED_MECH07_GATE_LF_SHA256 = (
    "b5d8e9b3c90da677210dba1f85fab4744a80f70bdfd49eab9b1c3076cf3af050"
)
PINNED_MECH07_SCHEMA_LF_SHA256 = (
    "ad847f061ce6cebcc0cf34ea048bee85410c85625a5fcbf0b057179fb4e976bf"
)


def _load_mod(name: str, path: Path) -> Any:
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _read_lf_bytes(path: Path) -> bytes:
    raw = path.read_bytes()
    return raw.replace(b"\r\n", b"\n") if b"\r\n" in raw else raw


def _sha256_lf(path: Path) -> str:
    return hashlib.sha256(_read_lf_bytes(path)).hexdigest()


def _len_lf(path: Path) -> int:
    return len(_read_lf_bytes(path))


def _sha256_canonical(obj: Any) -> str:
    raw = json.dumps(
        obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(ln)
        for ln in _read_lf_bytes(path).decode("utf-8").splitlines()
        if ln.strip()
    ]


def _build_forbidden_scrub_patterns() -> dict[str, re.Pattern[str]]:
    drive_letters = chr(67) + chr(68) + chr(99) + chr(100)
    win_drive = r"(?<![A-Za-z0-9_])[" + drive_letters + r"]:[\\/]"
    posix_users = r"(?<![A-Za-z0-9_])/" + "Us" + "ers" + r"/[A-Za-z0-9._-]+/"
    posix_home = r"(?<![A-Za-z0-9_])/" + "ho" + "me" + r"/[A-Za-z0-9._-]+/"
    local_user_word = r"\b" + "".join(chr(c) for c in (112, 97, 116, 114, 105)) + r"\b"
    cloud_sync = "One" + "Drive"
    file_uri = "fi" + "le" + ":///"
    gh_token = r"(?<![A-Za-z0-9_])(?:" + "gh" + "p_|" + "gh" + "o_|" + "github_" + "pat_)"
    hf_token = r"(?<![A-Za-z0-9_])" + "h" + "f_[A-Za-z0-9]{10,}"
    sk_token = r"(?<![A-Za-z0-9_-])" + "s" + "k-(?:proj-|live-|test-)?[A-Za-z0-9]{8,}"
    token_file = r"\b" + "hu" + r"g\.tx" + "t" + r"\b"
    appdata = "App" + "Data" + r"[\\/]"
    return {
        "windows_drive_path": re.compile(win_drive),
        "posix_users_path": re.compile(posix_users),
        "posix_home_path": re.compile(posix_home),
        "local_username": re.compile(local_user_word, re.IGNORECASE),
        "cloud_sync_folder": re.compile(cloud_sync, re.IGNORECASE),
        "local_file_uri": re.compile(file_uri, re.IGNORECASE),
        "github_token": re.compile(gh_token),
        "hf_token": re.compile(hf_token),
        "api_secret_prefix": re.compile(sk_token),
        "token_file_ref": re.compile(token_file, re.IGNORECASE),
        "windows_appdata": re.compile(appdata, re.IGNORECASE),
    }


def test_readonly_historical_pins_and_draft202012_schema() -> None:
    """Verify 8/8 read-only Mech-04 pins, Mech-07 gate pins, and Draft 2020-12 Bard schema."""
    prereg = json.loads(_read_lf_bytes(MECH04_PREREG_PATH).decode("utf-8"))
    assert prereg["preregistration_sha256"] == PINNED_MECH04_PREREG_SHA256
    for rel_p, meta in prereg["code_and_schema_pins"]["files"].items():
        fp = REPO_ROOT / rel_p
        assert fp.is_file()
        assert _sha256_lf(fp) == meta["sha256_lf_normalized"]
        assert _len_lf(fp) == meta["bytes_lf"]

    assert (
        _sha256_lf(REPO_ROOT / "experiments" / "compactrsi_mechanism_07" / "open_world_completeness_gate.py")
        == PINNED_MECH07_GATE_LF_SHA256
    )
    assert (
        _sha256_lf(REPO_ROOT / "schemas" / "open_world_abstention_gate.v1.schema.json")
        == PINNED_MECH07_SCHEMA_LF_SHA256
    )

    schema = json.loads(_read_lf_bytes(SCHEMA_PATH).decode("utf-8"))
    Draft202012Validator.check_schema(schema)
    assert schema["additionalProperties"] is False
    assert schema["properties"]["schema_version"]["const"] == "compactrsi.bard_correction_trajectory.v1"


def test_all_524_committed_trajectories_jsonschema_and_independent_verification() -> None:
    """Unconditionally validate Draft 2020-12 & independently re-verify all 480 Tier 1 + 44 Tier 2 trajectories."""
    ver = _load_mod("mech08_test_verifier", EXP_DIR / "independent_trajectory_verifier.py")
    schema = json.loads(_read_lf_bytes(SCHEMA_PATH).decode("utf-8"))
    validator = Draft202012Validator(schema)

    train_trajs = _load_jsonl(DATASETS_DIR / "bard_deferred_train_96quads.jsonl")
    dev_trajs = _load_jsonl(DATASETS_DIR / "bard_deferred_dev_24quads.jsonl")
    tier2_trajs = _load_jsonl(RECEIPTS_DIR / "mech08_live_npu_failure_harvest_audit.jsonl")
    quad_specs_doc = json.loads(_read_lf_bytes(DATASETS_DIR / "bard_deferred_quad_specs_120.json").decode("utf-8"))

    assert len(train_trajs) == 384
    assert len(dev_trajs) == 96
    assert len(tier2_trajs) == 44
    assert quad_specs_doc["n_quads"] == 120

    # Strict composition checks (0 clean canonical N1-N3; 58/38 train, 14/10 dev)
    train_quads_by_stratum: dict[str, set[str]] = {}
    for t in train_trajs:
        train_quads_by_stratum.setdefault(t["stratum"], set()).add(t["quad_id"])
    assert len(train_quads_by_stratum["contested_authority"]) == 58
    assert len(train_quads_by_stratum["unfamiliar_or_partial_rendering"]) == 38

    dev_quads_by_stratum: dict[str, set[str]] = {}
    for t in dev_trajs:
        dev_quads_by_stratum.setdefault(t["stratum"], set()).add(t["quad_id"])
    assert len(dev_quads_by_stratum["contested_authority"]) == 14
    assert len(dev_quads_by_stratum["unfamiliar_or_partial_rendering"]) == 10

    # Unconditional Draft 2020-12 validation on ALL 524 trajectories (0 bypass!)
    for tr in train_trajs + dev_trajs + tier2_trajs:
        errs = list(validator.iter_errors(tr))
        assert errs == [], f"Draft 2020-12 schema errors on {tr['trajectory_id']}: {errs}"
        assert tr["tank_deferral_proof"]["final_applicable"] is False
        assert tr["tank_deferral_proof"]["gate_decision"] != "CERTIFIED_CLOSED_WORLD_COMPLETE"
        assert tr["custody"]["claims_new_confirmation"] is False
        assert tr["custody"]["blc17_sealed_untouched"] is True
        assert tr["custody"]["hold_retained"] is True

    # Strictly separate Tier 1 vs Tier 2 provenance and custody
    for tr in train_trajs:
        assert tr["split"] == "bard_deferred_train"
        assert tr["initial_error"]["hypothesis_origin"] == "taxonomy_failure_hypothesis"
        assert tr["initial_error"]["live_telemetry_ref"] is None
        assert tr["custody"]["excluded_from_train_split"] is False
        assert tr["custody"]["eligible_for_future_sft_only_with_approval"] is True
    for tr in dev_trajs:
        assert tr["split"] == "bard_deferred_dev"
        assert tr["initial_error"]["hypothesis_origin"] == "taxonomy_failure_hypothesis"
        assert tr["initial_error"]["live_telemetry_ref"] is None
        assert tr["custody"]["excluded_from_train_split"] is True
        assert tr["custody"]["eligible_for_future_sft_only_with_approval"] is False
    for tr in tier2_trajs:
        assert tr["split"] == "retrospective_live_npu_audit_quarantine"
        assert tr["initial_error"]["hypothesis_origin"] == "live_frozen_nanbeige_xdna2_npu_telemetry"
        assert tr["initial_error"]["live_telemetry_ref"] is not None
        assert tr["custody"]["excluded_from_train_split"] is True
        assert tr["custody"]["eligible_for_future_sft_only_with_approval"] is False

    # Independent re-verification of ALL 480 Tier 1 trajectories strictly from disk specs
    spec_by_qid = {q["quad_id"]: q for q in quad_specs_doc["quads"]}
    by_qid: dict[str, list[dict[str, Any]]] = {}
    for tr in train_trajs + dev_trajs:
        by_qid.setdefault(tr["quad_id"], []).append(tr)
    assert len(by_qid) == 120

    for qid, q_trajs in by_qid.items():
        q_spec = spec_by_qid[qid]
        q_ok, q_reasons = ver.check_quad_counterfactual_consistency(q_spec, q_trajs)
        assert q_ok is True, f"Quad consistency failed on {qid}: {q_reasons}"
        for tr in q_trajs:
            res = ver.verify_trajectory(
                tr,
                passage=tr["passage"],
                pivot_query=tr["pivot_query"],
                canonical_csp_spec=q_spec["canonical_csp_spec"],
                csp_side_spec=q_spec["play_side_specs"][tr["play_id"]],
                quad_counterfactual_consistent=q_ok,
                check_embedded_verification=True,
            )
            assert res["verified_pass"] is True, f"Independent verifier failed on {tr['trajectory_id']}: {res['failure_reasons']}"
            assert res["tank_deferral_confirmed"] is True
            assert res["exact_solver_match"] is True
            assert res["semantic_meaning_verified"] is True
            assert res["all_spans_verbatim_and_hashed"] is True

    # Independent re-verification of ALL 44 Tier 2 trajectories against committed Mech-06/07 quads
    m6_quads = json.loads(_read_lf_bytes(REPO_ROOT / "experiments/compactrsi_mechanism_06/tasks/mech06_routing_gen_32quads.json").decode("utf-8"))
    m7_quads = json.loads(_read_lf_bytes(REPO_ROOT / "experiments/compactrsi_mechanism_07/tasks/mech07_prospective_open_world_32quads.json").decode("utf-8"))
    src_play_map = {
        p["play_id"]: (q, p)
        for q in (*m6_quads, *m7_quads)
        for p in q["plays"]
    }
    for tr in tier2_trajs:
        src_q, src_p = src_play_map[tr["play_id"]]
        res = ver.verify_trajectory(
            tr,
            passage=src_p["passage"],
            pivot_query=src_p["pivot_query"],
            canonical_csp_spec=src_q["canonical_csp_spec"],
            csp_side_spec=src_p["csp_side_spec"],
            quad_counterfactual_consistent=True,
            check_embedded_verification=True,
        )
        assert res["verified_pass"] is True, f"Tier 2 verifier failed on {tr['trajectory_id']}: {res['failure_reasons']}"
        assert res["tank_deferral_confirmed"] is True
        assert res["exact_solver_match"] is True


def test_adversarial_poison_battery_28_of_28_rejected() -> None:
    """Verify >= 24/24 (28/28) adversarial poisons are rejected fail-closed with 0 accepted."""
    ver = _load_mod("mech08_test_verifier", EXP_DIR / "independent_trajectory_verifier.py")
    audit_path = RECEIPTS_DIR / "mech08_adversarial_verifier_audit.json"
    committed = json.loads(_read_lf_bytes(audit_path).decode("utf-8"))
    assert _sha256_canonical({k: v for k, v in committed.items() if k != "audit_sha256"}) == committed["audit_sha256"]
    assert committed["total_poison_cases"] >= 24
    assert committed["accepted_poison_count"] == 0
    assert committed["rejected_fail_closed_count"] == committed["total_poison_cases"]
    assert committed["all_poisons_rejected_fail_closed"] is True

    # Re-run live on committed trajectories + disk quad specs
    train_trajs = _load_jsonl(DATASETS_DIR / "bard_deferred_train_96quads.jsonl")
    dev_trajs = _load_jsonl(DATASETS_DIR / "bard_deferred_dev_24quads.jsonl")
    quad_specs_doc = json.loads(_read_lf_bytes(DATASETS_DIR / "bard_deferred_quad_specs_120.json").decode("utf-8"))
    by_qid: dict[str, list[dict[str, Any]]] = {}
    for tr in train_trajs + dev_trajs:
        by_qid.setdefault(tr["quad_id"], []).append(tr)
    quads_by_id: dict[str, dict[str, Any]] = {}
    for q in quad_specs_doc["quads"]:
        qid = q["quad_id"]
        quads_by_id[qid] = {
            "quad_id": qid,
            "canonical_csp_spec": q["canonical_csp_spec"],
            "plays": [
                {
                    "play_id": tr["play_id"],
                    "passage": tr["passage"],
                    "pivot_query": tr["pivot_query"],
                    "csp_side_spec": q["play_side_specs"][tr["play_id"]],
                }
                for tr in by_qid[qid]
            ],
        }
    recomputed = ver.run_adversarial_poison_battery(train_trajs + dev_trajs, quads_by_id)
    assert recomputed["accepted_poison_count"] == 0
    assert recomputed["all_poisons_rejected_fail_closed"] is True
    assert recomputed["audit_sha256"] == committed["audit_sha256"]


def test_disjointness_governance_manifests_and_verify_only_replay(tmp_path: Path) -> None:
    """Verify 8-cohort disjointness, HOLD/BLC-17 governance, SHA-256 manifests, and --verify-only replay."""
    disj_path = RECEIPTS_DIR / "mech08_disjointness_and_tank_audit.json"
    summary_path = RECEIPTS_DIR / "mech08_summary.json"
    manifest_path = RECEIPTS_DIR / "mech08_manifest.json"

    disj = json.loads(_read_lf_bytes(disj_path).decode("utf-8"))
    summary = json.loads(_read_lf_bytes(summary_path).decode("utf-8"))
    manifest = json.loads(_read_lf_bytes(manifest_path).decode("utf-8"))
    prereg = json.loads(_read_lf_bytes(PREREG_PATH).decode("utf-8"))

    assert _sha256_canonical({k: v for k, v in disj.items() if k != "audit_sha256"}) == disj["audit_sha256"]
    assert _sha256_canonical({k: v for k, v in summary.items() if k != "summary_sha256"}) == summary["summary_sha256"]
    assert _sha256_canonical({k: v for k, v in manifest.items() if k != "manifest_sha256"}) == manifest["manifest_sha256"]
    assert _sha256_canonical({k: v for k, v in prereg.items() if k != "preregistration_sha256"}) == prereg["preregistration_sha256"]

    # Zero overlap across ALL 8 prior/sealed cohorts + train/dev
    d8 = disj["disjointness_8_cohorts_and_train_dev"]
    assert d8["n_prior_cohorts_checked"] == 8
    for k, v in d8.items():
        if "overlap" in k:
            assert v == 0, f"Disjointness violation: {k}={v}"
    assert d8["blc17_sealed_reserve_evaluated"] is False
    assert d8["blc17_sealed_manifest_sha256"] == PINNED_BLC17_MANIFEST_SHA256
    assert d8["blc23_cohort_sha256"] == PINNED_BLC23_COHORT_SHA256

    # Governance & compute invariants
    comp = summary["compute_and_resource_receipt"]
    assert comp["gpu_vram_mib"] == 0
    assert comp["live_npu_runs_executed"] == 0
    assert comp["training_steps_executed"] == 0
    assert comp["paid_llm_api_calls"] == 0
    assert comp["transformer_parameters_modified"] == 0

    gov = summary["governance_status"]
    assert gov["hold_retained"] is True
    assert gov["claims_new_confirmation"] is False
    assert gov["tiers_pooled"] is False
    assert gov["blc17_sealed_reserve_evaluated"] is False
    assert gov["blc17_unsealing_authorized"] is False
    assert gov["blc17_sealed_manifest_sha256"] == PINNED_BLC17_MANIFEST_SHA256

    assert prereg["execution_status"] == "PREREGISTERED_NOT_EXECUTED"
    assert prereg["approval_status"] == "REQUIRES_SEPARATE_APPROVAL"
    assert prereg["training_steps_executed"] == 0
    assert prereg["hold_retained"] is True
    assert prereg["sealed_reserve_governance"]["blc17_sealed_reserve_evaluated"] is False
    assert prereg["sealed_reserve_governance"]["blc17_unsealing_authorized"] is False

    # Manifest file SHA-256 + byte + record-count checks
    assert _sha256_lf(SCHEMA_PATH) == manifest["trajectory_schema"]["sha256"]
    assert _len_lf(SCHEMA_PATH) == manifest["trajectory_schema"]["bytes_lf"]
    for rel_sub, meta in manifest["files"].items():
        fp = EXP_DIR / Path(*rel_sub.split("/"))
        assert fp.is_file(), f"Missing manifest file: {rel_sub}"
        assert _sha256_lf(fp) == meta["sha256"]
        assert _len_lf(fp) == meta["bytes_lf"]
        if "record_count" in meta:
            assert len(_load_jsonl(fp)) == meta["record_count"]

    # Deterministic CPU --verify-only byte-exact check (CI-safe with or without external BPD checkout)
    runner = _load_mod("mech08_test_runner", EXP_DIR / "run_mechanism_08_bard_pipeline.py")
    assert runner.main(["--verify-only", "--out", str(tmp_path)]) == 0
    for rel_exact in (
        "datasets/bard_deferred_train_96quads.jsonl",
        "datasets/bard_deferred_dev_24quads.jsonl",
        "datasets/bard_deferred_quad_specs_120.json",
        "receipts/mech08_live_npu_failure_harvest_audit.jsonl",
        "receipts/mech08_adversarial_verifier_audit.json",
        "preregistration_future_sft_manifest.json",
    ):
        assert _sha256_lf(tmp_path / Path(*rel_exact.split("/"))) == _sha256_lf(
            EXP_DIR / Path(*rel_exact.split("/"))
        )


def test_mech08_scrub_clean_utf8_no_bom_and_no_local_paths_or_secrets() -> None:
    """Verify ZERO local paths, usernames, sync folders, file URIs, tokens, or BOMs across Mechanism-08."""
    patterns = _build_forbidden_scrub_patterns()
    targets: list[Path] = [DOCS_PATH, SCHEMA_PATH, Path(__file__).resolve()]
    targets.extend(
        sorted(
            p
            for p in EXP_DIR.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
        )
    )
    assert len(targets) >= 14

    for fp in targets:
        raw = fp.read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf"), f"UTF-8 BOM found in {fp.relative_to(REPO_ROOT)}"
        text = raw.decode("utf-8")
        for pat_name, rx in patterns.items():
            match = rx.search(text)
            assert match is None, (
                f"Scrub violation ({pat_name}) in {fp.relative_to(REPO_ROOT)}: {match.group(0)!r}"
            )
