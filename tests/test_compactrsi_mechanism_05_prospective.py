"""Tests for COMPACTRSI-MECHANISM-05 — Prospective Grounding Replication on Frozen XDNA2 NPU."""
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
SCHEMA_PATH = REPO_ROOT / "schemas" / "proof_carrying_grounding.v1.schema.json"
DOCS_PATH = REPO_ROOT / "docs" / "compactrsi_mechanism_05.md"
MECH04_PREREG_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_04" / "preregistration_manifest.json"
)
MECH04_PC_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_04" / "proof_carrying_n1n2.py"
)
MECH03_WC_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_03" / "witness_counter.py"
)

EXP_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_05"
TASKS_DIR = EXP_DIR / "tasks"
RECEIPTS_DIR = EXP_DIR / "receipts"
LEASE_PATH = EXP_DIR / "npu_exclusive_lease_manifest.json"

COHORT_MOD_PATH = EXP_DIR / "prospective_stagecraft_cohort.py"
SOLVER_MOD_PATH = EXP_DIR / "exact_solver_reference.py"
FIXTURES_MOD_PATH = EXP_DIR / "run_cpu_fixtures_and_lease.py"
RUNNER_MOD_PATH = EXP_DIR / "run_mechanism_05_prospective_npu.py"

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


def _load_module(name: str, path: Path) -> Any:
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
    if b"\r\n" in raw:
        raw = raw.replace(b"\r\n", b"\n")
    return raw


def _sha256_lf(path: Path) -> str:
    return hashlib.sha256(_read_lf_bytes(path)).hexdigest()


def _len_lf(path: Path) -> int:
    return len(_read_lf_bytes(path))


def _build_forbidden_scrub_patterns() -> dict[str, re.Pattern[str]]:
    # Build leak-detection regexes dynamically so this test module contains zero
    # literal drive paths, usernames, sync-folder names, file URIs, or token prefixes.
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


def test_mech04_readonly_code_and_schema_pins_intact() -> None:
    """Verify all 8 Mechanism-04 read-only code & schema pins are byte-exact LF-normalized."""
    fixtures_mod = _load_module("mech05_run_cpu_fixtures_and_lease", FIXTURES_MOD_PATH)
    pins = fixtures_mod.verify_mech04_code_and_schema_pins(REPO_ROOT)

    assert pins["verified"] is True
    assert pins["n_pinned_files_verified"] == 8
    assert pins["preregistration_sha256"] == PINNED_MECH04_PREREG_SHA256

    prereg = json.loads(_read_lf_bytes(MECH04_PREREG_PATH).decode("utf-8"))
    for rel_path, meta in prereg["code_and_schema_pins"]["files"].items():
        fp = REPO_ROOT / rel_path
        assert fp.is_file(), f"Missing read-only pinned file: {rel_path}"
        assert _sha256_lf(fp) == meta["sha256_lf_normalized"], f"Pin mismatch: {rel_path}"
        assert _len_lf(fp) == meta["bytes_lf"], f"Byte length mismatch: {rel_path}"


def test_prospective_32quads_disjointness_exact_solver_and_128_certificates() -> None:
    """Verify 32-quad cohort integrity, 5-cohort zero-overlap pins, exact solver, & 128 Draft 2020-12 certs."""
    cohort_mod = _load_module("mech05_prospective_stagecraft_cohort", COHORT_MOD_PATH)
    solver_mod = _load_module("mech05_exact_solver_reference", SOLVER_MOD_PATH)
    pc_mod = _load_module("mech04_proof_carrying_n1n2_ro", MECH04_PC_PATH)
    wc_mod = _load_module("mech03_witness_counter_ro", MECH03_WC_PATH)

    quads_path = TASKS_DIR / "mech05_prospective_32quads.json"
    manifest_path = TASKS_DIR / "mech05_prospective_32quads_manifest.json"
    assert quads_path.is_file()
    assert manifest_path.is_file()

    quads = json.loads(_read_lf_bytes(quads_path).decode("utf-8"))
    manifest = json.loads(_read_lf_bytes(manifest_path).decode("utf-8"))

    # Exact deterministic regeneration & SHA-256 verification
    assert _sha256_lf(quads_path) == manifest["mech05_prospective_32quads_sha256"]
    assert _len_lf(quads_path) == manifest["mech05_prospective_32quads_bytes"]
    mf_payload = {k: v for k, v in manifest.items() if k != "manifest_sha256"}
    assert sha256_canonical(mf_payload) == manifest["manifest_sha256"]
    assert cohort_mod.build_prospective_32quads(seed_base=41400000) == quads

    # Exact counts: 32 quads = 128 plays (8 per regime, 2 per style)
    assert len(quads) == 32
    assert sum(len(q["plays"]) for q in quads) == 128
    assert manifest["seed_base"] == 41400000
    assert manifest["blc17_sealed_reserve_evaluated"] is False
    assert manifest["blc17_sealed_reserve_overlap_count"] == 0
    assert manifest["blc17_sealed_manifest_sha256"] == PINNED_BLC17_MANIFEST_SHA256
    assert manifest["blc23_cohort_sha256"] == PINNED_BLC23_COHORT_SHA256

    # Committed manifest must prove live zero-overlap verification against ALL 5 cohorts
    mf_disj = manifest["disjointness"]
    assert mf_disj["blc17_sealed_manifest_verified_live"] is True
    assert mf_disj["blc23_cohort_verified_live"] is True
    for k, v in mf_disj.items():
        if "overlap" in k:
            assert v == 0, f"Non-zero overlap in committed manifest: {k}={v}"

    # Live in-repo disjointness check (gracefully runs without sibling BPD checkout in CI)
    live_disj = cohort_mod.verify_prospective_disjointness(quads, REPO_ROOT, strict=True)
    for k, v in live_disj.items():
        if "overlap" in k:
            assert v == 0, f"Non-zero live overlap: {k}={v}"
    assert live_disj["blc17_sealed_reserve_evaluated"] is False

    # Unconditional Draft 2020-12 JSON Schema validation on ALL 128 proof-carrying certificates
    schema = json.loads(_read_lf_bytes(SCHEMA_PATH).decode("utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    cert_validator = Draft202012Validator(schema)

    structured_exact = 0
    structured_anchors_ok = 0
    n4_deferrals = 0
    n4_false_fires = 0
    wc_n3_exact = 0
    wc_non_n3_false_fires = 0

    for quad in quads:
        for play in quad["plays"]:
            passage = play["passage"]
            query = play["pivot_query"]
            regime = play["nested_regime"]

            cert = pc_mod.adjudicate_proof_carrying(passage, query)
            assert list(cert_validator.iter_errors(cert)) == []
            ver = pc_mod.verify_proof_carrying_certificate(passage, cert)
            assert ver["certificate_verified"] is True
            assert ver["schema_valid"] is True
            assert ver["span_hashes_match"] is True
            assert ver["verdict_consistent"] is True

            if regime == "N4_independent_prose":
                if cert["applicable"]:
                    n4_false_fires += 1
                assert cert["applicable"] is False
                assert cert["regime"] == "OUT_OF_SCOPE_FREE_PROSE"
                assert cert["status"] == "ABSTAIN_DEFER_TO_GROUNDED_NEURAL"
                assert cert["evidence_spans"] == []
                n4_deferrals += 1
            else:
                assert cert["applicable"] is True
                assert ver["authority_valid"] is True
                assert cert["verdict"] == play["ground_truth_status"]
                cited = "\n".join(sp["quote"] for sp in cert["evidence_spans"])
                assert all(anc in cited for anc in play["required_evidence_anchors"])
                structured_exact += 1
                structured_anchors_ok += 1

            wc = wc_mod.audit_corroboration_witness_count(passage, query)
            assert wc_mod.verify_witness_counter_receipt(passage, wc) is True
            if regime == "N3_corroborated_indirect":
                assert wc["applicable"] is True
                assert wc["status"] == play["ground_truth_status"]
                wc_n3_exact += 1
            else:
                if wc["applicable"]:
                    wc_non_n3_false_fires += 1
                assert wc["applicable"] is False
                assert wc["status"] == "ABSTAIN"

    assert structured_exact == 96
    assert structured_anchors_ok == 96
    assert n4_deferrals == 32
    assert n4_false_fires == 0
    assert wc_n3_exact == 32
    assert wc_non_n3_false_fires == 0

    # Independent canonical-CSP exact symbolic solver reference: 128/128 (32/32 joint)
    bench = solver_mod.benchmark_suite_exact_solver(quads)
    assert bench["non_deployable_reference_ceiling"] is True
    assert bench["play_exact_matches"] == 128
    assert bench["joint_quad_matches"] == 32
    assert bench["independently_verified_plays"] == 128


def test_committed_receipts_jsonschema_pins_and_byte_exact_cpu_replay(tmp_path: Path) -> None:
    """Enforce Draft 2020-12 on all 160 committed bundles, verify all SHA-256 pins, & replay byte-exact."""
    audit_path = RECEIPTS_DIR / "mech05_cpu_fixture_audit.json"
    hw_path = RECEIPTS_DIR / "npu_hardware_receipt.json"
    tel_path = RECEIPTS_DIR / "npu_prospective_telemetry.jsonl"
    bundles_path = RECEIPTS_DIR / "mech05_prospective_bundles.jsonl"
    summary_path = RECEIPTS_DIR / "mech05_prospective_summary.json"
    manifest_path = RECEIPTS_DIR / "mech05_manifest.json"

    for fp in (LEASE_PATH, audit_path, hw_path, tel_path, bundles_path, summary_path, manifest_path):
        assert fp.is_file(), f"Missing committed Mechanism-05 artifact: {fp.name}"

    lease = json.loads(_read_lf_bytes(LEASE_PATH).decode("utf-8"))
    audit = json.loads(_read_lf_bytes(audit_path).decode("utf-8"))
    hw = json.loads(_read_lf_bytes(hw_path).decode("utf-8"))
    summary = json.loads(_read_lf_bytes(summary_path).decode("utf-8"))
    manifest = json.loads(_read_lf_bytes(manifest_path).decode("utf-8"))

    # 1) Verify canonical SHA-256 of lease, CPU fixture audit, hardware receipt, summary, & manifest
    assert sha256_canonical({k: v for k, v in lease.items() if k != "lease_manifest_sha256"}) == lease["lease_manifest_sha256"]
    assert sha256_canonical({k: v for k, v in audit.items() if k != "audit_sha256"}) == audit["audit_sha256"]
    assert sha256_canonical({k: v for k, v in hw.items() if k != "receipt_sha256"}) == hw["receipt_sha256"]
    assert sha256_canonical({k: v for k, v in summary.items() if k != "summary_sha256"}) == summary["summary_sha256"]
    assert sha256_canonical({k: v for k, v in manifest.items() if k != "manifest_sha256"}) == manifest["manifest_sha256"]

    # 2) Verify exclusive lease & hardware receipt invariants
    assert lease["discrete_gpu_vram_mib"] == 0
    assert lease["training_steps"] == 0
    assert lease["paid_llm_api_calls"] == 0
    assert lease["model"]["model_manifest_sha256"] == PINNED_NANBEIGE_MANIFEST_SHA256
    assert lease["model"]["n_loops"] == 2
    assert lease["sealed_reserve_governance"]["blc17_sealed_reserve_evaluated"] is False
    assert lease["sealed_reserve_governance"]["blc17_sealed_reserve_status"] == "STRICTLY_SEALED_UNTOUCHED"
    assert lease["sealed_reserve_governance"]["cohorts_pooled"] is False
    assert lease["pre_acquisition_exclusivity_check"]["competing_npu_processes_count"] == 0
    assert lease["pre_acquisition_exclusivity_check"]["exclusive_npu_available"] is True
    assert lease["planned_live_npu_execution"]["total_planned_live_npu_probes"] == 480

    assert hw["discrete_gpu_vram_mib"] == 0
    assert hw["training_steps"] == 0
    assert hw["paid_llm_api_calls"] == 0
    assert hw["n_plays_probed"] == 96
    assert hw["probes_per_play"] == 5
    assert hw["total_live_npu_probes"] == 480
    assert hw["model_manifest_sha256"] == PINNED_NANBEIGE_MANIFEST_SHA256
    assert hw["exclusive_lease_sha256"] == lease["lease_manifest_sha256"]
    assert hw["telemetry_jsonl_sha256"] == _sha256_lf(tel_path)
    assert hw["competing_npu_processes_at_launch"] == 0

    # 3) Verify CPU fixture audit passed 100%
    assert audit["all_cpu_fixtures_passed"] is True
    assert audit["adversarial_tamper_and_spoof_battery"]["accepted_tamper_count"] == 0
    assert audit["proof_carrying_audit_128_plays"]["n4_deterministic_false_fires"] == 0
    assert audit["readonly_mech03_witness_counter_audit_128_plays"]["non_n3_false_fires"] == 0

    # 4) Verify manifest file index matches every on-disk LF-normalized SHA-256 and byte length
    assert manifest["cohorts_pooled"] is False
    assert manifest["blc17_sealed_reserve_evaluated"] is False
    assert manifest["blc17_unsealing_authorized"] is False
    assert manifest["blc17_sealed_manifest_sha256"] == PINNED_BLC17_MANIFEST_SHA256
    assert manifest["summary_sha256"] == summary["summary_sha256"]
    assert manifest["exclusive_lease_sha256"] == lease["lease_manifest_sha256"]

    for fn, meta in manifest["files"].items():
        fp = RECEIPTS_DIR / fn
        assert fp.is_file(), f"Indexed receipt missing: {fn}"
        assert _sha256_lf(fp) == meta["sha256"], f"SHA-256 mismatch on {fn}"
        assert _len_lf(fp) == meta["bytes"], f"Byte length mismatch on {fn}"
        if "record_count" in meta:
            non_empty = [ln for ln in _read_lf_bytes(fp).decode("utf-8").splitlines() if ln.strip()]
            assert len(non_empty) == meta["record_count"]

    # 5) Validate ALL 160 committed episode bundles unconditionally under Draft 2020-12 jsonschema
    bundles = [
        json.loads(ln)
        for ln in _read_lf_bytes(bundles_path).decode("utf-8").splitlines()
        if ln.strip()
    ]
    assert len(bundles) == 160
    for bundle in bundles:
        assert_valid_episode_bundle(bundle, use_jsonschema=True)

    # 6) Verify key governance, non-pooling, dual-frontier, and BLC-23 cross-reference invariants
    ep = summary["epistemic_and_governance_pins"]
    assert ep["cohorts_pooled"] is False
    assert ep["blc17_sealed_reserve_evaluated"] is False
    assert ep["jsonschema_draft202012_enforced"] is True
    assert ep["review_time_reporting_contract"]["is_measured_human_time"] is False
    assert "M5_independent_exact_solver_reference" not in summary["mam02_deployable_4arms_hw_only_C_hw_only"]["arms"]
    assert "M5_independent_exact_solver_reference" not in summary["mam02_deployable_4arms_canonical_C"]["arms"]
    assert "M5_independent_exact_solver_reference" in summary["mam02_diagnostic_5arms_with_exact_ref_hw_only"]["arms"]
    assert summary["overall_32_quads_by_arm"]["M5_independent_exact_solver_reference"]["joint_count"] == "32/32"

    gv = summary["governance_verdict"]
    assert gv["cohorts_pooled"] is False
    assert gv["blc17_sealed_reserve_evaluated"] is False
    assert gv["blc17_unsealing_authorized"] is False
    if gv["any_falsifier_triggered"]:
        assert gv["verdict"] == "HOLD"
        assert gv["hold_retained"] is True

    # 7) Full deterministic CPU --replay-only verification (zero NPU hardware required!)
    runner_mod = _load_module("mech05_run_prospective_npu", RUNNER_MOD_PATH)
    rc = runner_mod.main(["--replay-only", "--out", str(tmp_path)])
    assert rc == 0

    replayed_summary = json.loads(_read_lf_bytes(tmp_path / "mech05_prospective_summary.json").decode("utf-8"))
    replayed_manifest = json.loads(_read_lf_bytes(tmp_path / "mech05_manifest.json").decode("utf-8"))

    assert replayed_summary["summary_sha256"] == summary["summary_sha256"]
    assert replayed_summary == summary
    assert replayed_manifest["manifest_sha256"] == manifest["manifest_sha256"]
    assert replayed_manifest == manifest
    assert _sha256_lf(tmp_path / "mech05_prospective_bundles.jsonl") == _sha256_lf(bundles_path)


def test_mech05_scrub_clean_utf8_no_bom_and_no_local_paths_or_secrets() -> None:
    """Verify ZERO local paths, usernames, sync-folder/local-URI strings, tokens, or BOMs across Mechanism-05."""
    patterns = _build_forbidden_scrub_patterns()
    targets: list[Path] = [
        DOCS_PATH,
        Path(__file__).resolve(),
    ]
    targets.extend(
        sorted(
            p
            for p in EXP_DIR.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
        )
    )
    assert len(targets) >= 12

    for fp in targets:
        raw = fp.read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf"), f"UTF-8 BOM found in {fp.relative_to(REPO_ROOT)}"
        text = raw.decode("utf-8")
        for pat_name, rx in patterns.items():
            match = rx.search(text)
            assert match is None, (
                f"Scrub violation ({pat_name}) in {fp.relative_to(REPO_ROOT)}: {match.group(0)!r}"
            )
