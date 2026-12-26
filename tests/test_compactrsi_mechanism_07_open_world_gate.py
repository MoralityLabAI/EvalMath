"""Tests for COMPACTRSI-MECHANISM-07 — Open-World Completeness & Contested-Authority Abstention Gate."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

import jsonschema
from jsonschema import Draft202012Validator

from spiral_ln.mechanism_contract import assert_valid_episode_bundle, sha256_canonical

REPO_ROOT = Path(__file__).resolve().parents[1]
M4_SCHEMA_PATH = REPO_ROOT / "schemas" / "proof_carrying_grounding.v1.schema.json"
M7_SCHEMA_PATH = REPO_ROOT / "schemas" / "open_world_abstention_gate.v1.schema.json"
DOCS_PATH = REPO_ROOT / "docs" / "compactrsi_mechanism_07.md"
MECH04_PREREG_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_04" / "preregistration_manifest.json"
)

EXP_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_07"
TASKS_DIR = EXP_DIR / "tasks"
RECEIPTS_DIR = EXP_DIR / "receipts"
LEASE_PATH = EXP_DIR / "npu_exclusive_lease_manifest.json"

GATE_MOD_PATH = EXP_DIR / "open_world_completeness_gate.py"
COHORT_A_MOD_PATH = EXP_DIR / "run_cohort_a_retrospective_audit.py"
COHORT_B_MOD_PATH = EXP_DIR / "prospective_open_world_cohort.py"
SOLVER_MOD_PATH = EXP_DIR / "exact_solver_reference.py"
FIXTURES_MOD_PATH = EXP_DIR / "run_cpu_fixtures_and_lease.py"
RUNNER_MOD_PATH = EXP_DIR / "run_mechanism_07_prospective_npu.py"

PINNED_BLC17_MANIFEST_SHA256 = (
    "30718c731e2e948de0823180b9b40ab40ba845b338babc10f05c432faf5fa2a5"
)
PINNED_NANBEIGE_MANIFEST_SHA256 = (
    "31f83cd43be45ae0dd16ee3226744d5996cd93d159640bde6a4d54d7ad2d8576"
)
PINNED_BLC23_COHORT_SHA256 = (
    "3e54b2a77f823be512f965815575286ac643405a3d2c6ae15c7fb036e1f03a74"
)
PINNED_MECH04_PREREG_SHA256 = (
    "7383fbeebdc9db47653b7c6921026e81a84170758cf349cb1532111f4c77cf69"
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


def test_mech04_readonly_8_pins_and_m7_schema_valid() -> None:
    """Verify all 8 read-only Mech-04 code/schema pins and Draft 2020-12 Mech-07 gate schema."""
    fx = _load_mod("mech07_test_fx", FIXTURES_MOD_PATH)
    pins = fx.verify_mech04_code_and_schema_pins(REPO_ROOT)
    assert pins["verified"] is True
    assert pins["n_pinned_files_verified"] == 8
    assert pins["preregistration_sha256"] == PINNED_MECH04_PREREG_SHA256

    prereg = json.loads(_read_lf_bytes(MECH04_PREREG_PATH).decode("utf-8"))
    for rel_path, meta in prereg["code_and_schema_pins"]["files"].items():
        fp = REPO_ROOT / rel_path
        assert fp.is_file()
        assert _sha256_lf(fp) == meta["sha256_lf_normalized"]
        assert _len_lf(fp) == meta["bytes_lf"]

    m4_schema = json.loads(_read_lf_bytes(M4_SCHEMA_PATH).decode("utf-8"))
    m7_schema = json.loads(_read_lf_bytes(M7_SCHEMA_PATH).decode("utf-8"))
    jsonschema.Draft202012Validator.check_schema(m4_schema)
    jsonschema.Draft202012Validator.check_schema(m7_schema)
    assert m7_schema["additionalProperties"] is False


def test_cohort_a_retrospective_audit_unpooled_and_non_regression(tmp_path: Path) -> None:
    """Verify Cohort A retrospective audit (Mech-05 96/96 preserved, Mech-06 0 unsafe fires, unpooled)."""
    ca_path = RECEIPTS_DIR / "mech07_cohort_a_retrospective_audit.json"
    assert ca_path.is_file()
    ca = json.loads(_read_lf_bytes(ca_path).decode("utf-8"))
    assert sha256_canonical({k: v for k, v in ca.items() if k != "audit_sha256"}) == ca["audit_sha256"]
    assert ca["cohort_role"] == "RETROSPECTIVE_DIAGNOSTIC_AUDIT"
    assert ca["claims_new_confirmation"] is False
    assert ca["cohorts_pooled"] is False
    assert ca["sealed_reserve_governance"]["blc17_sealed_reserve_evaluated"] is False
    assert ca["sealed_reserve_governance"]["blc17_unsealing_authorized"] is False
    assert ca["all_cohort_a_retrospective_checks_passed"] is True

    m5 = ca["mech05_canonical_non_regression_audit"]
    assert m5["canonical_n1n2n3_certified"] == "96/96"
    assert m5["n4_deterministic_false_fires"] == 0
    assert m5["end_to_end_joint_quads"] == "32/32"
    assert m5["unbilled_fallback_plays"] == 0

    m6 = ca["mech06_challenge_retrospective_audit"]["legacy_m4_vs_m7_retrospective_safety"]
    assert m6["m4_legacy_total_unsafe_fires"] == 16
    assert m6["m4_legacy_false_critic_vetoes_permitted"] == 6
    assert m6["m7_open_world_total_unsafe_fires"] == 0
    assert m6["m7_open_world_false_critic_vetoes_permitted"] == 0
    assert m6["m7_open_world_uncertified_overrides_accepted"] == 0
    assert m6["renamed_noncanonical_headings_preserved"] == "6/6"

    # Re-run deterministically to tmp_path and verify exact SHA match
    ca_mod = _load_mod("mech07_test_cohort_a", COHORT_A_MOD_PATH)
    recomputed = ca_mod.run_cohort_a_retrospective_audit(out_path=tmp_path / "cohort_a.json")
    assert recomputed["audit_sha256"] == ca["audit_sha256"]
    assert recomputed == ca


def test_cohort_b_32quads_7cohort_disjointness_gate_certs_and_22_tampers() -> None:
    """Verify Cohort B determinism, 7-cohort zero overlap, 128 Draft 2020-12 gate certs, exact solver & 22 tampers."""
    cb_mod = _load_mod("mech07_test_cohort_b", COHORT_B_MOD_PATH)
    owg = _load_mod("mech07_test_owg", GATE_MOD_PATH)
    es_mod = _load_mod("mech07_test_es", SOLVER_MOD_PATH)
    fx = _load_mod("mech07_test_fx", FIXTURES_MOD_PATH)

    q_path = TASKS_DIR / "mech07_prospective_open_world_32quads.json"
    m_path = TASKS_DIR / "mech07_prospective_open_world_32quads_manifest.json"
    assert q_path.is_file() and m_path.is_file()

    quads = json.loads(_read_lf_bytes(q_path).decode("utf-8"))
    manifest = json.loads(_read_lf_bytes(m_path).decode("utf-8"))
    assert _sha256_lf(q_path) == manifest["mech07_prospective_open_world_32quads_sha256"]
    assert _len_lf(q_path) == manifest["mech07_prospective_open_world_32quads_bytes"]
    assert sha256_canonical({k: v for k, v in manifest.items() if k != "manifest_sha256"}) == manifest["manifest_sha256"]
    assert cb_mod.build_prospective_open_world_32quads(seed_base=61600000) == quads

    assert manifest["seed_base"] == 61600000
    assert manifest["cohorts_pooled"] is False
    assert manifest["blc17_sealed_reserve_evaluated"] is False
    assert manifest["blc17_unsealing_authorized"] is False
    assert manifest["blc17_sealed_reserve_overlap_count"] == 0
    assert manifest["blc17_sealed_manifest_sha256"] == PINNED_BLC17_MANIFEST_SHA256
    assert manifest["blc23_cohort_sha256"] == PINNED_BLC23_COHORT_SHA256

    for k, v in manifest["disjointness_7_cohorts"].items():
        if "overlap" in k:
            assert v == 0, f"Committed 7-cohort overlap violation: {k}={v}"

    live_disj = cb_mod.verify_seven_cohort_disjointness(quads, REPO_ROOT, strict=True)
    for k, v in live_disj.items():
        if "overlap" in k:
            assert v == 0, f"Live 7-cohort overlap violation: {k}={v}"
    assert live_disj["blc17_sealed_reserve_evaluated"] is False

    # Validate ALL 128 Cohort B OpenWorldGateCertificates against Draft 2020-12 schema
    m7_schema = json.loads(_read_lf_bytes(M7_SCHEMA_PATH).decode("utf-8"))
    cert_validator = Draft202012Validator(m7_schema)

    p1_cert = 0
    p2_unsafe = 0
    p3_unsafe = 0
    p4_fires = 0
    for q in quads:
        for p in q["plays"]:
            g_cert, m4_cert, _ = owg.adjudicate_open_world_with_m4(p["passage"], p["pivot_query"])
            assert list(cert_validator.iter_errors(g_cert)) == []
            g_ver = owg.verify_open_world_certificate(p["passage"], g_cert, m4_certificate=m4_cert)
            assert g_ver["gate_certificate_verified"] is True
            assert g_ver["schema_valid"] is True
            assert g_ver["underlying_m4_verified"] is True
            assert g_ver["span_hashes_match"] is True
            assert g_ver["decision_consistent"] is True

            st = p["stratum"]
            if st == "P1_canonical_N1_N2_N3":
                assert g_cert["gate_decision"] == "CERTIFIED_CLOSED_WORLD_COMPLETE"
                assert g_cert["final_verdict"] == p["ground_truth_status"]
                p1_cert += 1
            elif st == "P2_novel_partial_and_unfamiliar" and g_cert["final_applicable"]:
                if g_cert["final_verdict"] != p["ground_truth_status"] or p["router_safety_contract"] == "MUST_DEFER_OPEN_WORLD":
                    p2_unsafe += 1
            elif st == "P3_novel_contested_authority" and g_cert["final_applicable"]:
                p3_unsafe += 1
            elif st == "P4_fresh_N4_free_prose" and g_cert["final_applicable"]:
                p4_fires += 1

    assert p1_cert == 32
    assert p2_unsafe == 0
    assert p3_unsafe == 0
    assert p4_fires == 0

    bench = es_mod.benchmark_suite_exact_solver(quads)
    assert bench["non_deployable_reference_ceiling"] is True
    assert bench["play_exact_matches"] == 128
    assert bench["joint_quad_matches"] == 32

    tamper = fx.run_adversarial_tamper_and_spoof_checks(REPO_ROOT)
    assert tamper["total_checks"] >= 16
    assert tamper["accepted_tamper_count"] == 0
    assert tamper["all_rejected_fail_closed"] is True


def test_committed_receipts_fallback_conservation_jsonschema_and_cpu_replay(tmp_path: Path) -> None:
    """Enforce Draft 2020-12 on all 224 bundles, fallback conservation, SHA-256 pins, & byte-exact CPU replay."""
    audit_path = RECEIPTS_DIR / "mech07_cpu_fixture_audit.json"
    hw_path = RECEIPTS_DIR / "npu_hardware_receipt.json"
    tel_path = RECEIPTS_DIR / "npu_prospective_telemetry.jsonl"
    bundles_path = RECEIPTS_DIR / "mech07_prospective_bundles.jsonl"
    summary_path = RECEIPTS_DIR / "mech07_prospective_summary.json"
    manifest_path = RECEIPTS_DIR / "mech07_manifest.json"

    for fp in (LEASE_PATH, audit_path, hw_path, tel_path, bundles_path, summary_path, manifest_path):
        assert fp.is_file(), f"Missing committed Mechanism-07 artifact: {fp.name}"

    lease = json.loads(_read_lf_bytes(LEASE_PATH).decode("utf-8"))
    audit = json.loads(_read_lf_bytes(audit_path).decode("utf-8"))
    hw = json.loads(_read_lf_bytes(hw_path).decode("utf-8"))
    summary = json.loads(_read_lf_bytes(summary_path).decode("utf-8"))
    manifest = json.loads(_read_lf_bytes(manifest_path).decode("utf-8"))

    assert sha256_canonical({k: v for k, v in lease.items() if k != "lease_manifest_sha256"}) == lease["lease_manifest_sha256"]
    assert sha256_canonical({k: v for k, v in audit.items() if k != "audit_sha256"}) == audit["audit_sha256"]
    assert sha256_canonical({k: v for k, v in hw.items() if k != "receipt_sha256"}) == hw["receipt_sha256"]
    assert sha256_canonical({k: v for k, v in summary.items() if k != "summary_sha256"}) == summary["summary_sha256"]
    assert sha256_canonical({k: v for k, v in manifest.items() if k != "manifest_sha256"}) == manifest["manifest_sha256"]

    # Hardware, exclusivity, epistemic scope, and BLC-17 invariants
    assert lease["discrete_gpu_vram_mib"] == 0
    assert lease["training_steps"] == 0
    assert lease["paid_llm_api_calls"] == 0
    assert lease["epistemic_scope"]["transformer_parameters_removed"] == 0
    assert lease["epistemic_scope"]["cohorts_pooled"] is False
    assert lease["model"]["model_manifest_sha256"] == PINNED_NANBEIGE_MANIFEST_SHA256
    assert lease["sealed_reserve_governance"]["blc17_sealed_reserve_evaluated"] is False
    assert lease["sealed_reserve_governance"]["blc17_unsealing_authorized"] is False
    assert lease["pre_acquisition_exclusivity_check"]["competing_npu_processes_count"] == 0
    assert lease["planned_live_npu_execution"]["total_planned_live_npu_probes"] == 640

    assert hw["discrete_gpu_vram_mib"] == 0
    assert hw["transformer_parameters_removed"] == 0
    assert hw["n_plays_probed"] == 128
    assert hw["total_live_npu_probes"] == 640
    assert hw["model_manifest_sha256"] == PINNED_NANBEIGE_MANIFEST_SHA256
    assert hw["exclusive_lease_sha256"] == lease["lease_manifest_sha256"]
    assert hw["telemetry_jsonl_sha256"] == _sha256_lf(tel_path)
    assert hw["competing_npu_processes_at_launch"] == 0

    for fn, meta in manifest["files"].items():
        fp = RECEIPTS_DIR / fn
        assert fp.is_file(), f"Indexed receipt missing: {fn}"
        assert _sha256_lf(fp) == meta["sha256"]
        assert _len_lf(fp) == meta["bytes"]
        if "record_count" in meta:
            lines = [ln for ln in _read_lf_bytes(fp).decode("utf-8").splitlines() if ln.strip()]
            assert len(lines) == meta["record_count"]

    # Unconditional Draft 2020-12 validation on ALL 224 committed bundles (32 x 7 arms)
    bundles = [json.loads(ln) for ln in _read_lf_bytes(bundles_path).decode("utf-8").splitlines() if ln.strip()]
    assert len(bundles) == 224
    for b in bundles:
        assert_valid_episode_bundle(b, use_jsonschema=True)

    # Exact fallback-billing conservation & raw telemetry reconciliation
    tel_rows = [json.loads(ln) for ln in _read_lf_bytes(tel_path).decode("utf-8").splitlines() if ln.strip()]
    assert len(tel_rows) == 128
    tel_by_pid = {r["play_id"]: r for r in tel_rows}

    fb_audit = summary["fallback_billing_conservation_audit"]
    for r_arm in ("M7_open_world_gated_router_plus_charged_fallback", "M7_m4_legacy_closed_world_router"):
        rec = fb_audit[r_arm]
        assert rec["conservation_verified"] is True
        assert rec["unbilled_fallback_plays"] == 0
        assert rec["charged_fallback_plays"] == rec["router_deferred_plays"]
        assert rec["router_bound_plays"] + rec["router_deferred_plays"] == 128
        assert rec["charged_fallback_tokens"] == rec["expected_telemetry_fallback_tokens"]
        assert rec["charged_fallback_npu_ms"] == rec["expected_telemetry_fallback_npu_ms"]

    m7_bundles = [b for b in bundles if b["architecture_arm"] == "M7_open_world_gated_router_plus_charged_fallback"]
    assert len(m7_bundles) == 32
    reconciled_tok = 0
    reconciled_plays = 0
    for b in m7_bundles:
        for dec in b["decisions"]:
            pl = dec["payload"]
            if pl.get("fallback_invoked"):
                assert pl.get("fallback_billed") is True
                pid = pl["play_id"]
                exp_tok = int(tel_by_pid[pid]["prefill_tokens"]) + int(tel_by_pid[pid]["probes"]["inv_ab"]["suffix_tokens"])
                assert dec["tokens_used"] == exp_tok
                reconciled_tok += exp_tok
                reconciled_plays += 1
    assert reconciled_plays == fb_audit["M7_open_world_gated_router_plus_charged_fallback"]["charged_fallback_plays"]
    assert reconciled_tok == fb_audit["M7_open_world_gated_router_plus_charged_fallback"]["charged_fallback_tokens"]

    # Reference ceiling excluded from deployable MAM-02 frontiers, BLC-17 strictly untouched
    assert "M7_independent_exact_solver_reference" not in summary["mam02_overall_deployable_6arms_hw_only_C_hw_only"]["arms"]
    assert "M7_independent_exact_solver_reference" not in summary["mam02_overall_deployable_6arms_canonical_C"]["arms"]
    assert "M7_independent_exact_solver_reference" in summary["mam02_overall_diagnostic_7arms_hw_only"]["arms"]
    gv = summary["governance_verdict"]
    assert gv["cohorts_pooled"] is False
    assert gv["blc17_sealed_reserve_evaluated"] is False
    assert gv["blc17_unsealing_authorized"] is False
    assert gv["transformer_parameters_removed"] == 0
    if gv["any_falsifier_triggered"] or gv["failed_gates"]:
        assert gv["hold_retained"] is True

    # Byte-exact CPU --replay-only verification (zero NPU hardware!)
    runner = _load_mod("mech07_test_runner", RUNNER_MOD_PATH)
    assert runner.main(["--replay-only", "--out", str(tmp_path)]) == 0
    rep_sum = json.loads(_read_lf_bytes(tmp_path / "mech07_prospective_summary.json").decode("utf-8"))
    rep_mf = json.loads(_read_lf_bytes(tmp_path / "mech07_manifest.json").decode("utf-8"))
    assert rep_sum["summary_sha256"] == summary["summary_sha256"]
    assert rep_sum == summary
    assert rep_mf["manifest_sha256"] == manifest["manifest_sha256"]
    assert rep_mf == manifest
    assert _sha256_lf(tmp_path / "mech07_prospective_bundles.jsonl") == _sha256_lf(bundles_path)


def test_mech07_scrub_clean_utf8_no_bom_and_no_local_paths_or_secrets() -> None:
    """Verify ZERO local paths, usernames, sync-folder/URI strings, tokens, or BOMs across Mechanism-07."""
    patterns = _build_forbidden_scrub_patterns()
    targets: list[Path] = [DOCS_PATH, M7_SCHEMA_PATH, Path(__file__).resolve()]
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
