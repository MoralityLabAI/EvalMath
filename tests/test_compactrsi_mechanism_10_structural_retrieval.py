"""Tests for COMPACTRSI-MECHANISM-10 — Structural Retrieval vs BM25 & Live NPU Dense Retrieval."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator

REPO_ROOT = Path(__file__).resolve().parents[1]
EXP_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_10"
RECEIPTS_DIR = EXP_DIR / "receipts"
SCHEMAS_DIR = EXP_DIR / "schemas"
TYPED_SIG_SCHEMA_PATH = SCHEMAS_DIR / "typed_constraint_signature_index.v1.schema.json"
EVAL_SCHEMA_PATH = SCHEMAS_DIR / "structural_retrieval_eval.v1.schema.json"
LEASE_PATH = EXP_DIR / "npu_exclusive_lease_manifest.json"
DOCS_PATH = REPO_ROOT / "docs" / "compactrsi_mechanism_10.md"

PINNED_NANBEIGE_MANIFEST_SHA256 = (
    "31f83cd43be45ae0dd16ee3226744d5996cd93d159640bde6a4d54d7ad2d8576"
)
PINNED_NEMOTRON_MANIFEST_SHA256 = (
    "7fc32d54896e220b95c3d8faaab97216a5a9d81fb3a0187d878a1069678f5325"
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
    tml_token = r"(?<![A-Za-z0-9_-])" + "tm" + "l-[A-Za-z0-9_-]{12,}"
    token_file = r"\b(?:" + "hu" + r"g\.tx" + "t|" + "tin" + r"ker\.tx" + "t)\b"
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
        "tinker_secret_prefix": re.compile(tml_token),
        "token_file_ref": re.compile(token_file, re.IGNORECASE),
        "windows_appdata": re.compile(appdata, re.IGNORECASE),
    }


def test_readonly_pins_and_both_draft202012_schemas() -> None:
    """Verify read-only Mech-04..09 pins and unconditional Draft 2020-12 meta-schema validity."""
    pf = _load_mod("_mech10_t_pf", EXP_DIR / "run_cpu_preflight_and_lease.py")
    pins = pf.verify_mech10_historical_pins(REPO_ROOT)
    assert pins["verified"] is True
    assert pins["mech04_pinned_files_verified"] == 8

    for sp in (TYPED_SIG_SCHEMA_PATH, EVAL_SCHEMA_PATH):
        schema = json.loads(_read_lf_bytes(sp).decode("utf-8"))
        Draft202012Validator.check_schema(schema)
        assert schema["additionalProperties"] is False


def test_panel1_cross_genre_tank_deferral_and_nine_cohort_disjointness() -> None:
    """Verify 64/64 Panel 1 Tank-deferred, exact CSP verified, 0 overlap across all 9 cohorts & BLC-17."""
    cg = _load_mod("_mech10_t_cg", EXP_DIR / "cross_genre_quads.py")
    doc = json.loads(_read_lf_bytes(cg.DEFAULT_PANEL1_PATH).decode("utf-8"))
    assert doc["n_quads"] == 16
    assert doc["n_plays"] == 64
    assert doc["tank_deferred_verified_count"] == 64
    assert _sha256_canonical({k: v for k, v in doc.items() if k != "dataset_sha256"}) == doc["dataset_sha256"]

    disj = cg.verify_nine_cohort_disjointness(doc["quads"], repo_root=REPO_ROOT, strict=True)
    assert disj["root_overlap_all_prior"] == 0
    assert disj["passage_sha256_overlap_all_prior"] == 0
    assert disj["world_hash_overlap_all_prior"] == 0
    assert disj["shingle12_overlap_all_prior"] == 0
    assert disj["rule_id_overlap_all_prior"] == 0
    assert disj["surname_overlap_all_prior"] == 0
    assert disj["blc17_sealed_reserve_evaluated"] is False
    assert disj["blc17_unsealing_authorized"] is False
    assert disj["blc17_sealed_reserve_status"] == "STRICTLY_SEALED_UNTOUCHED"
    assert disj["blc17_sealed_reserve_overlap_count"] == 0

    plays = cg.load_mech10_eval_panels(REPO_ROOT)
    assert len(plays) == 80
    assert sum(1 for p in plays if p.panel_id == cg.PANEL1_ID) == 64
    assert sum(1 for p in plays if p.panel_id == cg.PANEL2_ID) == 16
    assert {p.surface_genre for p in plays if p.panel_id == cg.PANEL1_ID} == set(cg.SURFACE_GENRES)


def test_retrievers_zero_leakage_typed_schema_and_equal_budget_lock() -> None:
    """Validate all 464 AnnotOgre signatures against Draft 2020-12, dense index SHA, & <=5% budget lock."""
    cg = _load_mod("_mech10_t_cg", EXP_DIR / "cross_genre_quads.py")
    ret = _load_mod("_mech10_t_ret", EXP_DIR / "structural_retrievers.py")
    m9_banks = ret._load_mech09_banks_readonly()

    sig_schema = json.loads(_read_lf_bytes(TYPED_SIG_SCHEMA_PATH).decode("utf-8"))
    sig_validator = Draft202012Validator(sig_schema)

    bard_bank = m9_banks.load_arm2_bard_deferred_bank(REPO_ROOT)
    eval_plays = cg.load_mech10_eval_panels(REPO_ROOT)
    dense_idx = ret.load_saved_dense_index(ret.DEFAULT_DENSE_INDEX_PATH)
    anno_idx = ret.load_saved_annotogre_index(ret.DEFAULT_ANNOTOGRE_INDEX_PATH)

    assert dense_idx["discrete_gpu_vram_mib"] == 0
    assert dense_idx["zero_label_leakage"] is True
    assert dense_idx["model_manifest_sha256"] == PINNED_NEMOTRON_MANIFEST_SHA256

    assert len(anno_idx) == len(bard_bank) + len(eval_plays) == 464
    for rec in anno_idx.values():
        assert list(sig_validator.iter_errors(rec)) == []
        assert rec["zero_label_leakage"] is True

    billing = json.loads(_read_lf_bytes(ret.DEFAULT_ANNOTOGRE_BILLING_PATH).decode("utf-8"))
    assert float(billing["paid_api_cost_usd"]) == 0.0
    assert billing["zero_label_leakage"] is True

    prompts, rule_ranks = ret.build_all_mech10_prompts(eval_plays, bard_bank, dense_idx, anno_idx)
    eval_pids = {p.play_id for p in eval_plays}
    for arm_id in ret.DEPLOYABLE_ARMS:
        assert len(prompts[arm_id]) == 80
        for spec in prompts[arm_id]:
            assert len(spec.retrieved_exemplar_ids) == 2
            assert len(set(spec.retrieved_exemplar_ids)) == 2
            assert not (set(spec.retrieved_exemplar_ids) & eval_pids)

    budget = ret.audit_equal_context_budget(prompts)
    assert budget["all_slices_budget_matched"] is True
    for sl_name in ("overall", "panel1_cross_genre_fresh", "panel2_mech09_n4_ood_replication"):
        sl = budget["by_slice"][sl_name]
        assert sl["dense_vs_bm25_rel_delta_cpu"] <= 0.05
        assert sl["annotogre_vs_bm25_rel_delta_cpu"] <= 0.05

    diag = ret.compute_intrinsic_retrieval_diagnostics(eval_plays, bard_bank, prompts, rule_ranks, anno_idx)
    # Surface-trap regression check: AnnotOgre must have 0% footnote-trap rate on pure prose!
    assert diag["by_panel"]["panel1_cross_genre_fresh"][ret.ARM_ANNOTOGRE]["surface_trap_footnote_rate_at_2"] == 0.0
    assert diag["by_panel"]["panel2_mech09_n4_ood_replication"][ret.ARM_ANNOTOGRE]["surface_trap_footnote_rate_at_2"] == 0.0


def test_adversarial_detectors_label_leak_budget_violation_and_gate_tamper() -> None:
    """Adversarial self-test (20/20), label-leak schema rejection, budget violation detector, & gate tamper."""
    cg = _load_mod("_mech10_t_cg", EXP_DIR / "cross_genre_quads.py")
    ret = _load_mod("_mech10_t_ret", EXP_DIR / "structural_retrievers.py")
    aud = _load_mod("_mech10_t_aud", EXP_DIR / "extraction_auditor_m10.py")
    eval_plays = cg.load_mech10_eval_panels(REPO_ROOT)

    # 1. 20/20 adversarial extraction auditor self-test + degenerate always-ABSTAIN guard
    adv = aud.run_m10_adversarial_auditor_self_test(eval_plays)
    assert adv["total_adversarial_cases"] == 20
    assert adv["caught_adversarial_cases"] == 20
    assert adv["all_adversarial_cases_caught"] is True
    assert adv["degenerate_always_abstain_guard"]["caught_cleanly"] is True

    # 2. Adversarial label-leak detector: injecting gold_verdict into typed signature fails Draft 2020-12!
    anno_idx = ret.load_saved_annotogre_index(ret.DEFAULT_ANNOTOGRE_INDEX_PATH)
    sample_rec = copy.deepcopy(next(iter(anno_idx.values())))
    sample_rec["signature"]["gold_verdict"] = "ACTIVE"
    assert len(ret.validate_typed_signature_record(sample_rec)) > 0

    sample_rec2 = copy.deepcopy(next(iter(anno_idx.values())))
    sample_rec2["zero_label_leakage"] = False
    assert len(ret.validate_typed_signature_record(sample_rec2)) > 0

    # 3. Adversarial budget violation detector: inflating AnnotOgre prompt length by 12% fails lock!
    m9_banks = ret._load_mech09_banks_readonly()
    bard_bank = m9_banks.load_arm2_bard_deferred_bank(REPO_ROOT)
    dense_idx = ret.load_saved_dense_index(ret.DEFAULT_DENSE_INDEX_PATH)
    prompts, _ = ret.build_all_mech10_prompts(eval_plays, bard_bank, dense_idx, anno_idx)
    inflated = dict(prompts)
    inflated[ret.ARM_ANNOTOGRE] = [
        type(s)(
            **{
                **s.__dict__,
                "estimated_tokens_cpu": round(s.estimated_tokens_cpu * 1.12),
            }
        )
        for s in prompts[ret.ARM_ANNOTOGRE]
    ]
    bad_budget = ret.audit_equal_context_budget(inflated)
    assert bad_budget["all_slices_budget_matched"] is False

    # 4. Adversarial DataGoblin distillation gate tamper check
    gate_path = RECEIPTS_DIR / "datagoblin_distillation_gate_manifest.json"
    gate = json.loads(_read_lf_bytes(gate_path).decode("utf-8"))
    assert gate["status"] == "PREREGISTERED_NOT_EXECUTED"
    assert gate["training_steps"] == 0
    assert gate["weight_updates"] == 0
    assert _sha256_canonical({k: v for k, v in gate.items() if k != "manifest_sha256"}) == gate["manifest_sha256"]
    tampered_gate = dict(gate)
    tampered_gate["training_steps"] = 1
    assert _sha256_canonical({k: v for k, v in tampered_gate.items() if k != "manifest_sha256"}) != tampered_gate["manifest_sha256"]


def test_all_240_committed_audits_schema_manifests_governance_and_cpu_replay(tmp_path: Path) -> None:
    """Validate all 240 audits against Draft 2020-12, pin hashes, and verify zero-hardware CPU replay."""
    eval_schema = json.loads(_read_lf_bytes(EVAL_SCHEMA_PATH).decode("utf-8"))
    eval_validator = Draft202012Validator(eval_schema)

    lease = json.loads(_read_lf_bytes(LEASE_PATH).decode("utf-8"))
    preflight = json.loads(_read_lf_bytes(RECEIPTS_DIR / "mechanism_10_preflight_summary.json").decode("utf-8"))
    hw = json.loads(_read_lf_bytes(RECEIPTS_DIR / "npu_hardware_receipt.json").decode("utf-8"))
    eval_doc = json.loads(_read_lf_bytes(RECEIPTS_DIR / "mechanism_10_extraction_evaluation.json").decode("utf-8"))
    gate = json.loads(_read_lf_bytes(RECEIPTS_DIR / "datagoblin_distillation_gate_manifest.json").decode("utf-8"))
    manifest = json.loads(_read_lf_bytes(RECEIPTS_DIR / "mech10_manifest.json").decode("utf-8"))
    audits = _load_jsonl(RECEIPTS_DIR / "mech10_extraction_audits.jsonl")
    telemetry = _load_jsonl(RECEIPTS_DIR / "npu_extraction_telemetry.jsonl")

    # Canonical SHA-256 integrity across every committed artifact
    assert _sha256_canonical({k: v for k, v in lease.items() if k != "lease_manifest_sha256"}) == lease["lease_manifest_sha256"]
    assert _sha256_canonical({k: v for k, v in preflight.items() if k != "preflight_sha256"}) == preflight["preflight_sha256"]
    assert _sha256_canonical({k: v for k, v in hw.items() if k != "receipt_sha256"}) == hw["receipt_sha256"]
    assert _sha256_canonical({k: v for k, v in eval_doc.items() if k != "evaluation_sha256"}) == eval_doc["evaluation_sha256"]
    assert _sha256_canonical({k: v for k, v in gate.items() if k != "manifest_sha256"}) == gate["manifest_sha256"]
    assert _sha256_canonical({k: v for k, v in manifest.items() if k != "manifest_sha256"}) == manifest["manifest_sha256"]

    # Exact record counts & unconditional Draft 2020-12 validation on ALL 240 audit records
    assert len(telemetry) == 240
    assert len(audits) == 240
    for rec in audits:
        errs = list(eval_validator.iter_errors(rec))
        assert errs == [], f"Draft 2020-12 validation error on {rec['arm_id']}/{rec['play_id']}: {errs}"
        assert _sha256_canonical({k: v for k, v in rec.items() if k != "audit_sha256"}) == rec["audit_sha256"]

    # Hardware, zero-VRAM, zero-cost, zero-training, and BLC-17 custody invariants
    assert hw["total_npu_calls"] == 240
    assert hw["discrete_gpu_vram_mib"] == 0
    assert hw["weight_updates"] == 0
    assert hw["training_steps"] == 0
    assert hw["paid_api_cost_usd"] == 0.0
    assert hw["model_manifest_sha256"] == PINNED_NANBEIGE_MANIFEST_SHA256
    assert hw["exclusive_lease_sha256"] == lease["lease_manifest_sha256"]
    assert hw["telemetry_jsonl_sha256"] == _sha256_lf(RECEIPTS_DIR / "npu_extraction_telemetry.jsonl")

    assert eval_doc["realized_equal_context_budget_audit"]["all_slices_realized_budget_matched"] is True
    assert eval_doc["epistemic_scope"]["weight_updates"] == 0
    assert eval_doc["epistemic_scope"]["training_steps"] == 0
    assert eval_doc["epistemic_scope"]["datagoblin_distillation_executed"] is False
    assert eval_doc["epistemic_scope"]["discrete_gpu_vram_mib"] == 0
    assert eval_doc["epistemic_scope"]["paid_api_cost_usd"] == 0.0
    assert eval_doc["epistemic_scope"]["panels_pooled"] is False

    gov = eval_doc["governance_verdict"]
    assert gov["hold_retained"] is True
    assert gov["blc17_sealed_reserve_evaluated"] is False
    assert gov["blc17_unsealing_authorized"] is False
    assert gov["blc17_sealed_manifest_sha256"] == PINNED_BLC17_MANIFEST_SHA256
    assert gov["blc17_sealed_reserve_status"] == "STRICTLY_SEALED_UNTOUCHED"

    # Manifest file pins
    for fn, meta in manifest["files"].items():
        fp = RECEIPTS_DIR / fn
        assert fp.is_file(), f"Missing manifest receipt: {fn}"
        assert _sha256_lf(fp) == meta["sha256"]
        assert _len_lf(fp) == meta["bytes_lf"]
        if "record_count" in meta:
            assert len(_load_jsonl(fp)) == meta["record_count"]

    # Byte-exact deterministic CPU --replay-only without NPU or Tinker hardware!
    runner = _load_mod("_mech10_t_runner", EXP_DIR / "run_mechanism_10_structural_npu.py")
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
    for fn in (
        "mech10_extraction_audits.jsonl",
        "mechanism_10_extraction_evaluation.json",
        "datagoblin_distillation_gate_manifest.json",
    ):
        assert _read_lf_bytes(tmp_path / fn) == _read_lf_bytes(RECEIPTS_DIR / fn), f"Replay mismatch on {fn}"


def test_scrub_utf8_no_bom_and_size_cap() -> None:
    """Verify UTF-8 without BOM, zero local paths/usernames/secrets, and < 10 MB total size."""
    patterns = _build_forbidden_scrub_patterns()
    targets: list[Path] = [
        p for p in EXP_DIR.rglob("*") if p.is_file() and "__pycache__" not in p.parts
    ]
    if DOCS_PATH.is_file():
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

    assert total_bytes < 10 * 1024 * 1024, f"Mechanism-10 artifacts exceed 10 MB: {total_bytes}"
    with pytest.raises(RuntimeError):
        runner = _load_mod("_mech10_t_runner", EXP_DIR / "run_mechanism_10_structural_npu.py")
        runner.verify_exclusive_lease_manifest(LEASE_PATH, expected_prompts_manifest_sha="0" * 64)
