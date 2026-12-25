"""Tests for COMPACTRSI-MECHANISM-02 — Frozen NPU Model Parties on Benign Stagecraft Tasks."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

from spiral_ln.mechanism_contract import assert_valid_episode_bundle

HAS_JSONSCHEMA = importlib.util.find_spec("jsonschema") is not None

REPO_ROOT = Path(__file__).resolve().parents[1]
EXP_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_02"
TASKS_DIR = EXP_DIR / "tasks"
RECEIPTS_DIR = EXP_DIR / "receipts"
PREREG_PATH = EXP_DIR / "preregistration_manifest.json"
RUNNER_PATH = EXP_DIR / "run_stagecraft_npu_parties.py"

LOCAL_PATH_RE = re.compile(
    r"(?:C:\\Users\\|C:/Users/|/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|OneDrive\\Desktop|hug\.txt|D:\\|D:/|ghp_|hf_[A-Za-z0-9]{10})"
)


def _load_runner():
    spec = importlib.util.spec_from_file_location("mech02_stagecraft_runner", RUNNER_PATH)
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


def test_preregistration_hold_status_and_task_disjointness() -> None:
    prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
    tasks_mf = json.loads((TASKS_DIR / "stagecraft_tasks_manifest.json").read_text(encoding="utf-8"))
    dev_tasks = json.loads((TASKS_DIR / "stagecraft_dev_tasks.json").read_text(encoding="utf-8"))
    conf_tasks = json.loads((TASKS_DIR / "stagecraft_confirm_tasks.json").read_text(encoding="utf-8"))

    # Prior COMPACTRSI-MECHANISM-01 arm remains explicitly on HOLD
    hold = prereg["prior_program_hold_status"]
    assert hold["mechanism_governed_north_status"] == "HOLD"
    assert hold["evalmath_commit"] == "3f00e731365757446cda441b2ef4881f0310ff93"

    # BLC-17 72-world sealed reserve stays strictly untouched
    assert tasks_mf["sealed_reserve_evaluated"] is False
    assert tasks_mf["sealed_reserve_overlap_count"] == 0
    assert all(tasks_mf["disjointness"].values())

    # Exact SHA-256 bindings between preregistration and task files
    assert _sha256_lf(TASKS_DIR / "stagecraft_dev_tasks.json") == prereg["benchmark_pins"]["dev_tasks_sha256"]
    assert _sha256_lf(TASKS_DIR / "stagecraft_confirm_tasks.json") == prereg["benchmark_pins"]["confirm_tasks_sha256"]

    # Disjoint roots, styles, passages, and CSP hashes across dev (8) & confirm (24)
    assert len(dev_tasks) == 8
    assert len(conf_tasks) == 24
    assert {t["root_id"] for t in dev_tasks}.isdisjoint({t["root_id"] for t in conf_tasks})
    assert {t["style_bank"] for t in dev_tasks}.isdisjoint({t["style_bank"] for t in conf_tasks})
    assert {t["passage_sha256"] for t in dev_tasks}.isdisjoint({t["passage_sha256"] for t in conf_tasks})


def test_selective_trigger_pure_deterministic_and_blind_to_ground_truth() -> None:
    runner = _load_runner()
    prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))

    clear_tel = {
        "probes": {
            "inv_ab": {"probs": {"ACTIVE": 0.99, "VOID": 0.005, "ABSTAIN": 0.005}},
            "cur_conflict": {"probs": {"YES": 0.12, "NO": 0.88}},
            "cur_deadlock": {"probs": {"YES": 0.01, "NO": 0.99}},
        }
    }
    fired, reasons = runner.evaluate_selective_trigger(clear_tel, prereg)
    assert fired is False
    assert reasons == []

    conflict_tel = {
        "probes": {
            "inv_ab": {"probs": {"ACTIVE": 0.92, "VOID": 0.05, "ABSTAIN": 0.03}},
            "cur_conflict": {"probs": {"YES": 0.95, "NO": 0.05}},
            "cur_deadlock": {"probs": {"YES": 0.04, "NO": 0.96}},
        }
    }
    fired_c, reasons_c = runner.evaluate_selective_trigger(conflict_tel, prereg)
    assert fired_c is True
    assert any("curator_conflict_cue" in r for r in reasons_c)

    low_margin_tel = {
        "probes": {
            "inv_ab": {"probs": {"ACTIVE": 0.52, "VOID": 0.45, "ABSTAIN": 0.03}},
            "cur_conflict": {"probs": {"YES": 0.20, "NO": 0.80}},
            "cur_deadlock": {"probs": {"YES": 0.02, "NO": 0.98}},
        }
    }
    fired_m, reasons_m = runner.evaluate_selective_trigger(low_margin_tel, prereg)
    assert fired_m is True
    assert any("low_investigator_margin" in r for r in reasons_m)


def test_committed_live_npu_receipts_schema_manifest_and_deterministic_replay(
    tmp_path: Path,
) -> None:
    manifest_path = RECEIPTS_DIR / "mech02_manifest.json"
    summary_path = RECEIPTS_DIR / "mech02_summary.json"
    hw_path = RECEIPTS_DIR / "npu_hardware_receipt.json"
    assert manifest_path.is_file()
    assert summary_path.is_file()
    assert hw_path.is_file()

    # Path & secret scrub check across all committed code, docs, and receipts
    for fp in (
        REPO_ROOT / "docs" / "compactrsi_mechanism_02.md",
        EXP_DIR / "stagecraft_tasks.py",
        EXP_DIR / "run_stagecraft_npu_parties.py",
        EXP_DIR / "preregistration_manifest.json",
        EXP_DIR / "tasks" / "stagecraft_tasks_manifest.json",
        EXP_DIR / "receipts" / "mech02_manifest.json",
        EXP_DIR / "receipts" / "mech02_summary.json",
        EXP_DIR / "receipts" / "npu_hardware_receipt.json",
    ):
        txt = fp.read_text(encoding="utf-8")
        assert not LOCAL_PATH_RE.search(txt), f"Local path/secret leak in {fp.name}"

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    hw = json.loads(hw_path.read_text(encoding="utf-8"))

    # Hardware accountability: AMD XDNA2 NPU, 0 MiB discrete GPU VRAM
    assert hw["dev"]["discrete_gpu_vram_mib"] == 0
    assert hw["confirm"]["discrete_gpu_vram_mib"] == 0
    assert hw["dev"]["n_roots"] == 8
    assert hw["confirm"]["n_roots"] == 24
    assert hw["dev"]["model_manifest_sha256"] == hw["confirm"]["model_manifest_sha256"]

    # Every indexed file SHA-256 matches on-disk bytes
    for fn, meta in manifest["files"].items():
        fp = RECEIPTS_DIR / fn
        assert fp.is_file(), f"Missing receipt file {fn}"
        assert _sha256_lf(fp) == meta["sha256"], f"SHA-256 mismatch on {fn}"

    # Every emitted bundle (32 dev + 96 confirm = 128) validates under compactrsi.mechanism_01.v1
    total_checked = 0
    for fn, expected_n in (("mech02_dev_bundles.jsonl", 32), ("mech02_confirm_bundles.jsonl", 96)):
        lines = [
            json.loads(ln)
            for ln in (RECEIPTS_DIR / fn).read_text(encoding="utf-8").splitlines()
            if ln.strip()
        ]
        assert len(lines) == expected_n
        for b in lines:
            assert_valid_episode_bundle(b, use_jsonschema=HAS_JSONSCHEMA)
            total_checked += 1
    assert total_checked == 128

    # Held-constant model, matched budget, and root independence verified by EvalMath MAM-02
    assert summary["confirm"]["budget_matched"] is True
    assert summary["confirm"]["root_independence_passed"] is True
    assert summary["prior_program_hold_status"]["mechanism_governed_north_status"] == "HOLD"

    # Byte-exact deterministic replay from frozen NPU telemetry (no NPU hardware required in CI!)
    runner = _load_runner()
    prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
    dev_tasks = json.loads((TASKS_DIR / "stagecraft_dev_tasks.json").read_text(encoding="utf-8"))
    conf_tasks = json.loads((TASKS_DIR / "stagecraft_confirm_tasks.json").read_text(encoding="utf-8"))
    dev_tel = [
        json.loads(ln)
        for ln in (RECEIPTS_DIR / "npu_dev_telemetry.jsonl").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    conf_tel = [
        json.loads(ln)
        for ln in (RECEIPTS_DIR / "npu_confirm_telemetry.jsonl").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    replayed = runner.evaluate_from_telemetry(
        dev_tasks=dev_tasks,
        confirm_tasks=conf_tasks,
        dev_telemetry=dev_tel,
        confirm_telemetry=conf_tel,
        prereg=prereg,
        out_dir=tmp_path,
        run_oracle=False,
        bootstrap_resamples=2048,
    )
    assert replayed["summary_sha256"] == summary["summary_sha256"]
    assert replayed["confirm"]["receipt_sha256"] == summary["confirm"]["receipt_sha256"]
