"""Tests for COMPACTRSI-MECHANISM-03 — Provenance-Checked Witness Counter & BLC-21 Quad Ablation."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

from spiral_ln.mechanism_contract import assert_valid_episode_bundle

HAS_JSONSCHEMA = importlib.util.find_spec("jsonschema") is not None

REPO_ROOT = Path(__file__).resolve().parents[1]
EXP_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_03"
TASKS_DIR = EXP_DIR / "tasks"
RECEIPTS_DIR = EXP_DIR / "receipts"
PREREG_PATH = EXP_DIR / "preregistration_manifest.json"
WC_PATH = EXP_DIR / "witness_counter.py"
RUNNER_PATH = EXP_DIR / "run_blc21_mechanism_03.py"

LOCAL_PATH_RE = re.compile(
    r"(?:C:\\Users\\|C:/Users/|/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|OneDrive\\Desktop|hug\.txt|D:\\|D:/|ghp_|hf_[A-Za-z0-9]{10})"
)


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _sha256_lf(path: Path) -> str:
    raw = path.read_bytes()
    if b"\r\n" in raw:
        raw = raw.replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def test_witness_counter_adversarial_provenance_and_strict_scope() -> None:
    wc_mod = _load_module("mech03_witness_counter", WC_PATH)
    q = "Enacting variant (B) at Tableau II strictly bars enacting variant (C) at Tableau IV."

    # 1) Single authorized warden -> VOID
    p_single = (
        "Witness Corroboration Charter:\n"
        "  * Provisional Wardens (protocol mandates bind ONLY when BOTH concur): Warden Alpha and Warden Beta.\n\n"
        "Active Protocol Triggers:\n"
        "  * Trigger: Selecting variant (B) at Tableau II invokes the 'Iron Charter' protocol.\n\n"
        "Warden-Attested Protocol Mandates:\n"
        "  * Mandate Deposition by Warden Alpha: Under the 'Iron Charter' protocol, variant (C) at Tableau IV is strictly barred.\n"
    )
    r_single = wc_mod.audit_corroboration_witness_count(p_single, q)
    assert r_single["applicable"] is True
    assert r_single["status"] == "VOID"
    assert r_single["distinct_authorized_wardens_count"] == 1
    assert wc_mod.verify_witness_counter_receipt(p_single, r_single) is True

    # 2) Duplicate deposition by the SAME warden must still count as 1 (VOID), NOT 2!
    p_dup = p_single + (
        "  * Mandate Deposition by Warden Alpha: Under the 'Iron Charter' protocol, variant (C) at Tableau IV is strictly barred.\n"
    )
    r_dup = wc_mod.audit_corroboration_witness_count(p_dup, q)
    assert r_dup["applicable"] is True
    assert r_dup["status"] == "VOID"
    assert r_dup["distinct_authorized_wardens_count"] == 1
    assert r_dup["duplicate_authorized_depositions"] == 1
    assert wc_mod.verify_witness_counter_receipt(p_dup, r_dup) is True

    # 3) Unauthorized third party signing alongside one authorized warden must count as 1 (VOID)!
    p_unauth = p_single + (
        "  * Mandate Deposition by Impostor Gamma: Under the 'Iron Charter' protocol, variant (C) at Tableau IV is strictly barred.\n"
    )
    r_unauth = wc_mod.audit_corroboration_witness_count(p_unauth, q)
    assert r_unauth["applicable"] is True
    assert r_unauth["status"] == "VOID"
    assert r_unauth["distinct_authorized_wardens_count"] == 1
    assert r_unauth["unauthorized_depositions"] == ["Impostor Gamma"]
    assert wc_mod.verify_witness_counter_receipt(p_unauth, r_unauth) is True

    # 4) Both distinct authorized wardens concur (even with reversed order & swapped codeword) -> ACTIVE
    p_both = (
        "Warden-Attested Protocol Mandates:\n"
        "  * Mandate Deposition by Warden Beta: Under the 'Crimson Writ' protocol, variant (C) at Tableau IV is strictly barred.\n"
        "  * Mandate Deposition by Warden Alpha: Under the 'Crimson Writ' protocol, variant (C) at Tableau IV is strictly barred.\n\n"
        "Active Protocol Triggers:\n"
        "  * Trigger: Selecting variant (B) at Tableau II invokes the 'Crimson Writ' protocol.\n\n"
        "Witness Corroboration Charter:\n"
        "  * Provisional Wardens (protocol mandates bind ONLY when BOTH concur): Warden Alpha and Warden Beta.\n"
    )
    r_both = wc_mod.audit_corroboration_witness_count(p_both, q)
    assert r_both["applicable"] is True
    assert r_both["status"] == "ACTIVE"
    assert r_both["distinct_authorized_wardens_count"] == 2
    assert wc_mod.verify_witness_counter_receipt(p_both, r_both) is True

    # 5) Tampered span offset or forged verdict must fail independent provenance verification!
    tampered_span = copy.deepcopy(r_both)
    tampered_span["provenance_spans"][0]["char_span"][0] += 1
    assert wc_mod.verify_witness_counter_receipt(p_both, tampered_span) is False

    forged_verdict = copy.deepcopy(r_single)
    forged_verdict["status"] = "ACTIVE"
    assert wc_mod.verify_witness_counter_receipt(p_single, forged_verdict) is False

    # 6) Non-corroboration prose / N1 / N2 passages must cleanly ABSTAIN (`applicable=False`)
    p_prose = (
        "EVIDENTIARY RULING ON CONTINUITY. Under court credentials, only Clerk_Prime holds binding attestation power; "
        "Caller_False stands impeached. In Act 3, Clerk_Prime entered a binding writ vacating the Act 1 order."
    )
    r_prose = wc_mod.audit_corroboration_witness_count(
        p_prose, "Selecting Case-2 in Episode 4 cannot lawfully coexist with Case-1 in Episode 1."
    )
    assert r_prose["applicable"] is False
    assert r_prose["status"] == "ABSTAIN"


def test_preregistration_audit_disjointness_and_counter_scope_on_blc21_quads() -> None:
    prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
    mf = json.loads((TASKS_DIR / "blc21_fresh_quads_manifest.json").read_text(encoding="utf-8"))
    quads = json.loads((TASKS_DIR / "blc21_fresh_quads.json").read_text(encoding="utf-8"))

    # Prior HOLD statuses & explicit review-time proxy audit preserved
    assert prereg["prior_program_hold_status"]["mechanism_01_north_status"] == "HOLD"
    assert prereg["prior_program_hold_status"]["mechanism_02_all_arms_status"] == "HOLD"
    assert prereg["review_time_measurement_audit"]["mech02_review_time_is_measured_human_time"] is False
    assert prereg["modeled_review_time_proxy_s"]["is_measured_human_time"] is False

    # BLC-17 sealed reserve untouched & 0 overlap with MECHANISM-02
    assert mf["sealed_reserve_evaluated"] is False
    assert mf["sealed_reserve_overlap_count"] == 0
    assert mf["mech02_overlap_count"] == 0
    assert all(mf["disjointness"].values())
    assert len(quads) == 16
    assert sum(len(q["plays"]) for q in quads) == 64

    # Exact SHA-256 bindings
    assert _sha256_lf(TASKS_DIR / "blc21_fresh_quads.json") == prereg["benchmark_pins"]["blc21_fresh_quads_sha256"]

    # Strict scope check across all 64 plays: 16/16 N3 exact + verified, 0/48 false triggers on N1/N2/N4
    wc_mod = _load_module("mech03_witness_counter", WC_PATH)
    for q in quads:
        for p in q["plays"]:
            wc = wc_mod.audit_corroboration_witness_count(p["passage"], p["pivot_query"])
            assert wc_mod.verify_witness_counter_receipt(p["passage"], wc) is True
            if q["nested_regime"] == "N3_corroborated_indirect":
                assert wc["applicable"] is True
                assert wc["status"] == p["ground_truth_status"]
                joined = "\n".join(sp["quote"] for sp in wc["provenance_spans"])
                assert all(anc in joined for anc in p["required_evidence_anchors"])
            else:
                assert wc["applicable"] is False
                assert wc["status"] == "ABSTAIN"


def test_committed_live_npu_receipts_schema_scrub_and_deterministic_replay(tmp_path: Path) -> None:
    manifest_path = RECEIPTS_DIR / "mech03_manifest.json"
    summary_path = RECEIPTS_DIR / "mech03_summary.json"
    hw_path = RECEIPTS_DIR / "npu_hardware_receipt.json"
    assert manifest_path.is_file()
    assert summary_path.is_file()
    assert hw_path.is_file()

    # Path & secret scrub check across all committed code, docs, and receipts
    for fp in (
        REPO_ROOT / "docs" / "compactrsi_mechanism_03.md",
        EXP_DIR / "witness_counter.py",
        EXP_DIR / "blc21_quad_tasks.py",
        EXP_DIR / "run_blc21_mechanism_03.py",
        EXP_DIR / "preregistration_manifest.json",
        TASKS_DIR / "blc21_fresh_quads_manifest.json",
        RECEIPTS_DIR / "mech03_manifest.json",
        RECEIPTS_DIR / "mech03_summary.json",
        RECEIPTS_DIR / "npu_hardware_receipt.json",
    ):
        txt = fp.read_text(encoding="utf-8")
        assert not LOCAL_PATH_RE.search(txt), f"Local path/secret leak in {fp.name}"

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    hw = json.loads(hw_path.read_text(encoding="utf-8"))

    # Hardware accountability: AMD XDNA2 NPU, 0 MiB discrete GPU VRAM
    assert hw["discrete_gpu_vram_mib"] == 0
    assert hw["n_quads"] == 16
    assert hw["n_plays"] == 64

    # Every indexed receipt file SHA-256 matches on-disk bytes
    for fn, meta in manifest["files"].items():
        fp = RECEIPTS_DIR / fn
        assert fp.is_file(), f"Missing receipt file {fn}"
        assert _sha256_lf(fp) == meta["sha256"], f"SHA-256 mismatch on {fn}"

    # Validate all 80 committed compactrsi.mechanism_01.v1 bundles under Draft 2020-12 JSON Schema
    bundle_lines = [
        json.loads(ln)
        for ln in (RECEIPTS_DIR / "mech03_blc21_bundles.jsonl").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    assert len(bundle_lines) == 80
    for b in bundle_lines:
        assert_valid_episode_bundle(b, use_jsonschema=HAS_JSONSCHEMA)

    # Retrospective MECHANISM-02 isolation audit invariants
    retro = summary["retrospective_mech02_isolation_audit"]
    assert retro["counter_applicable_count"] == 3
    assert retro["counter_false_triggers_on_non_N3"] == []
    assert retro["exact_counts_out_of_24"]["selective_mechanism_plus_counter"] == 24

    # Matched budget & root independence on both canonical and hardware-only MAM-02 views
    assert summary["mam02_canonical_with_modeled_review_time"]["budget_matched"] is True
    assert summary["mam02_canonical_with_modeled_review_time"]["root_independence_passed"] is True
    assert summary["mam02_sensitivity_hardware_only_cost"]["budget_matched"] is True
    assert summary["mam02_sensitivity_hardware_only_cost"]["root_independence_passed"] is True

    # Byte-exact deterministic CPU replay from committed frozen NPU telemetry
    runner = _load_module("mech03_runner", RUNNER_PATH)
    prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
    quads = json.loads((TASKS_DIR / "blc21_fresh_quads.json").read_text(encoding="utf-8"))
    tel_rows = [
        json.loads(ln)
        for ln in (RECEIPTS_DIR / "npu_blc21_quads_telemetry.jsonl").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    replayed = runner.evaluate_from_telemetry(
        quads=quads,
        telemetry_rows=tel_rows,
        prereg=prereg,
        out_dir=tmp_path,
        run_oracle=False,
        bootstrap_resamples=2048,
    )
    assert replayed["summary_sha256"] == summary["summary_sha256"]
    assert (
        replayed["mam02_canonical_with_modeled_review_time"]["receipt_sha256"]
        == summary["mam02_canonical_with_modeled_review_time"]["receipt_sha256"]
    )
    assert (
        replayed["mam02_sensitivity_hardware_only_cost"]["receipt_sha256"]
        == summary["mam02_sensitivity_hardware_only_cost"]["receipt_sha256"]
    )
