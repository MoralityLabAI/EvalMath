"""Tests for COMPACTRSI-MECHANISM-09 — Matched-Baseline Extraction Qualification & CPU Replay."""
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
EXP_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_09"
RECEIPTS_DIR = EXP_DIR / "receipts"
SCHEMA_PATH = EXP_DIR / "schemas" / "unfamiliar_extraction_eval.v1.schema.json"
LEASE_PATH = EXP_DIR / "npu_exclusive_lease_manifest.json"
DOCS_PATH = REPO_ROOT / "docs" / "compactrsi_mechanism_09.md"

PINNED_NANBEIGE_MANIFEST_SHA256 = (
    "31f83cd43be45ae0dd16ee3226744d5996cd93d159640bde6a4d54d7ad2d8576"
)
PINNED_BLC17_MANIFEST_SHA256 = (
    "30718c731e2e948de0823180b9b40ab40ba845b338babc10f05c432faf5fa2a5"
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
    """Verify read-only Mech-04/07/08 pins and Draft 2020-12 extraction audit schema."""
    pf = _load_mod("_mech09_t_pf", EXP_DIR / "run_cpu_preflight_and_lease.py")
    pins = pf.verify_historical_readonly_pins(REPO_ROOT)
    assert pins["verified"] is True
    assert pins["mech04_pinned_files_verified"] == 8

    schema = json.loads(_read_lf_bytes(SCHEMA_PATH).decode("utf-8"))
    Draft202012Validator.check_schema(schema)
    assert schema["additionalProperties"] is False
    assert schema["properties"]["schema_version"]["const"] == "compactrsi.unfamiliar_extraction_eval.v1"
    assert schema["$defs"]["extraction_payload"]["additionalProperties"] is False


def test_exemplar_banks_disjointness_zero_leakage_and_budget_matching() -> None:
    """Verify 96 canonical Arm 1 + 384 Bard Arm 2 banks, 0 eval overlap, 0 leakage, <= 5% budget."""
    banks = _load_mod("_mech09_t_banks", EXP_DIR / "matched_exemplar_banks.py")
    arm1 = banks.load_arm1_canonical_n1n3_bank(REPO_ROOT)
    arm2 = banks.load_arm2_bard_deferred_bank(REPO_ROOT)
    eval_plays = banks.load_eval_panels(REPO_ROOT)
    prompts = banks.build_all_arm_prompts(eval_plays, arm1, arm2)

    assert len(arm1) == 96
    assert len(arm2) == 384
    assert len(eval_plays) == 112
    assert sum(1 for p in eval_plays if p.panel_id == "Panel_1_bard_deferred_dev") == 96
    assert sum(1 for p in eval_plays if p.panel_id == "Panel_2_mech07_P4_N4_retention") == 16

    eval_qids = {p.quad_id for p in eval_plays}
    eval_pids = {p.play_id for p in eval_plays}
    eval_shas = {p.passage_sha256 for p in eval_plays}
    for bank in (arm1, arm2):
        assert len({e.quad_id for e in bank} & eval_qids) == 0
        assert len({e.exemplar_id for e in bank} & eval_pids) == 0
        assert len({e.passage_sha256 for e in bank} & eval_shas) == 0

    for arm_id in (banks.ARM_CANONICAL_BASELINE, banks.ARM_BARD_TRAJECTORIES):
        assert len(prompts[arm_id]) == 112
        for spec in prompts[arm_id]:
            assert len(spec.retrieved_exemplar_ids) == 2
            assert len(set(spec.retrieved_exemplar_ids)) == 2
            assert not (set(spec.retrieved_exemplar_ids) & eval_pids)

    budget = banks.audit_prompt_budget_matching(prompts)
    assert budget["prompt_budget_matched"] is True
    assert budget["arm1_vs_arm2_rel_delta_estimated_tokens_cpu"] <= 0.05


def test_adversarial_auditor_self_test_and_golden_112_calibration() -> None:
    """Verify >= 16/16 (20/20) adversarial cases caught + degenerate guard + 112/112 golden pass."""
    banks = _load_mod("_mech09_t_banks", EXP_DIR / "matched_exemplar_banks.py")
    aud = _load_mod("_mech09_t_aud", EXP_DIR / "extraction_four_stage_auditor.py")
    eval_plays = banks.load_eval_panels(REPO_ROOT)

    adv = aud.run_adversarial_auditor_self_test(eval_plays)
    assert adv["total_adversarial_cases"] >= 16
    assert adv["caught_adversarial_cases"] == adv["total_adversarial_cases"]
    assert adv["all_adversarial_cases_caught"] is True
    assert adv["degenerate_always_abstain_guard"]["caught_cleanly"] is True

    pf_committed = json.loads(_read_lf_bytes(RECEIPTS_DIR / "mech09_cpu_preflight_audit.json").decode("utf-8"))
    assert pf_committed["adversarial_auditor_self_test"]["self_test_sha256"] == adv["self_test_sha256"]

    golden_recs = [
        aud.audit_single_play(
            arm_id=banks.ARM_BARD_TRAJECTORIES,
            panel_id=p.panel_id,
            stratum=p.stratum,
            taxonomy_family=p.taxonomy_family,
            quad_id=p.quad_id,
            play_id=p.play_id,
            variant=p.variant,
            side=p.side,
            passage=p.passage,
            pivot_query=p.pivot_query,
            canonical_csp_spec=p.canonical_csp_spec,
            csp_side_spec=p.csp_side_spec,
            required_evidence_anchors=p.required_evidence_anchors,
            retrieved_exemplar_ids=[],
            prompt_tokens=100,
            completion_tokens=40,
            wall_latency_s=0.0,
            raw_generated_text=json.dumps(p.reference_extraction_json),
        )
        for p in eval_plays
    ]
    gsum = aud.summarize_audit_slice(golden_recs)
    assert gsum["stage_a_verbatim_rate"] == 1.0
    assert gsum["stage_b_semantic_rate"] == 1.0
    assert gsum["stage_c_exact_rate"] == 1.0
    assert gsum["stage_d_play_exact_rate"] == 1.0
    assert gsum["stage_d_quad_joint_rate"] == 1.0
    assert gsum["false_consistency_count"] == 0


def test_all_336_committed_audits_schema_manifests_governance_and_cpu_replay(tmp_path: Path) -> None:
    """Validate all 336 committed audits against Draft 2020-12, pin hashes, and verify CPU replay."""
    schema = json.loads(_read_lf_bytes(SCHEMA_PATH).decode("utf-8"))
    validator = Draft202012Validator(schema)

    lease = json.loads(_read_lf_bytes(LEASE_PATH).decode("utf-8"))
    preflight = json.loads(_read_lf_bytes(RECEIPTS_DIR / "mech09_cpu_preflight_audit.json").decode("utf-8"))
    hw = json.loads(_read_lf_bytes(RECEIPTS_DIR / "npu_hardware_receipt.json").decode("utf-8"))
    summary = json.loads(_read_lf_bytes(RECEIPTS_DIR / "mech09_extraction_summary.json").decode("utf-8"))
    manifest = json.loads(_read_lf_bytes(RECEIPTS_DIR / "mech09_manifest.json").decode("utf-8"))
    audits = _load_jsonl(RECEIPTS_DIR / "mech09_extraction_audits.jsonl")
    telemetry = _load_jsonl(RECEIPTS_DIR / "npu_extraction_telemetry.jsonl")

    # Canonical SHA-256 integrity across every receipt
    assert _sha256_canonical({k: v for k, v in lease.items() if k != "lease_manifest_sha256"}) == lease["lease_manifest_sha256"]
    assert _sha256_canonical({k: v for k, v in preflight.items() if k != "preflight_audit_sha256"}) == preflight["preflight_audit_sha256"]
    assert _sha256_canonical({k: v for k, v in hw.items() if k != "receipt_sha256"}) == hw["receipt_sha256"]
    assert _sha256_canonical({k: v for k, v in summary.items() if k != "summary_sha256"}) == summary["summary_sha256"]
    assert _sha256_canonical({k: v for k, v in manifest.items() if k != "manifest_sha256"}) == manifest["manifest_sha256"]

    # Exact record counts & unconditional Draft 2020-12 validation on ALL 336 audit records
    assert len(telemetry) == 336
    assert len(audits) == 336
    for rec in audits:
        errs = list(validator.iter_errors(rec))
        assert errs == [], f"Draft 2020-12 validation error on {rec['arm_id']}/{rec['play_id']}: {errs}"
        assert _sha256_canonical({k: v for k, v in rec.items() if k != "audit_sha256"}) == rec["audit_sha256"]

    # Hardware, epistemic scope, prompt budget, and governance custody invariants
    assert hw["total_npu_calls"] == 336
    assert hw["discrete_gpu_vram_mib"] == 0
    assert hw["weight_updates"] == 0
    assert hw["training_steps"] == 0
    assert hw["paid_llm_api_calls"] == 0
    assert hw["paid_api_cost_usd"] == 0.0
    assert hw["model_manifest_sha256"] == PINNED_NANBEIGE_MANIFEST_SHA256
    assert hw["exclusive_lease_sha256"] == lease["lease_manifest_sha256"]
    assert hw["telemetry_jsonl_sha256"] == _sha256_lf(RECEIPTS_DIR / "npu_extraction_telemetry.jsonl")

    assert summary["realized_prompt_budget_audit"]["realized_prompt_budget_matched"] is True
    assert summary["realized_prompt_budget_audit"]["arm1_vs_arm2_realized_rel_delta"] <= 0.05
    assert summary["epistemic_scope"]["weight_updates"] == 0
    assert summary["epistemic_scope"]["training_steps"] == 0
    assert summary["epistemic_scope"]["is_parametric_lora_sft"] is False
    assert summary["epistemic_scope"]["discrete_gpu_vram_mib"] == 0
    assert summary["governance_and_pins"]["review_time_reporting_contract"]["is_measured_human_time"] is False

    gov = summary["governance_verdict"]
    assert gov["hold_retained"] is True
    assert gov["blc17_sealed_reserve_evaluated"] is False
    assert gov["blc17_unsealing_authorized"] is False
    assert gov["blc17_sealed_manifest_sha256"] == PINNED_BLC17_MANIFEST_SHA256
    assert manifest["hold_retained"] is True
    assert manifest["blc17_sealed_reserve_evaluated"] is False
    assert manifest["blc17_unsealing_authorized"] is False

    # Manifest file SHA-256 & byte-length pins
    assert _sha256_lf(SCHEMA_PATH) == manifest["extraction_schema"]["sha256"]
    assert _len_lf(SCHEMA_PATH) == manifest["extraction_schema"]["bytes_lf"]
    for fn, meta in manifest["files"].items():
        fp = RECEIPTS_DIR / fn
        assert fp.is_file(), f"Missing manifest receipt: {fn}"
        assert _sha256_lf(fp) == meta["sha256"]
        assert _len_lf(fp) == meta["bytes_lf"]
        if "record_count" in meta:
            assert len(_load_jsonl(fp)) == meta["record_count"]

    # Byte-exact deterministic CPU --replay-only without NPU hardware
    runner = _load_mod("_mech09_t_runner", EXP_DIR / "run_mechanism_09_extraction_npu.py")
    assert (
        runner.main(
            [
                "--replay-only",
                "--telemetry",
                str(RECEIPTS_DIR / "npu_extraction_telemetry.jsonl"),
                "--out",
                str(tmp_path),
            ]
        )
        == 0
    )
    for fn in ("mech09_extraction_audits.jsonl", "mech09_extraction_summary.json", "mech09_manifest.json"):
        assert _read_lf_bytes(tmp_path / fn) == _read_lf_bytes(RECEIPTS_DIR / fn), f"Replay mismatch on {fn}"


def test_scrub_utf8_no_bom_and_size_cap() -> None:
    """Verify UTF-8 without BOM, zero local paths/usernames/secrets, and < 10 MB total size."""
    patterns = _build_forbidden_scrub_patterns()
    targets: list[Path] = [
        p for p in EXP_DIR.rglob("*") if p.is_file() and "__pycache__" not in p.parts
    ]
    targets.append(DOCS_PATH)
    targets.append(Path(__file__).resolve())

    total_bytes = 0
    for fp in sorted(targets):
        raw = fp.read_bytes()
        total_bytes += len(raw)
        assert not raw.startswith(b"\xef\xbb\xbf"), f"UTF-8 BOM detected in {fp.name}"
        text = raw.decode("utf-8")
        for label, pat in patterns.items():
            m = pat.search(text)
            assert m is None, f"Scrub hit ({label}) in {fp.name}: {m.group(0)!r}"

    assert total_bytes < 10 * 1024 * 1024, f"Mechanism-09 artifacts exceed 10 MB: {total_bytes}"
