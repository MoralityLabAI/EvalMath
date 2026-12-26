"""COMPACTRSI-MECHANISM-07 — Phase 1 CPU Fixture Audit, Tamper Battery & Exclusive NPU Lease Freezer.

CPU-only deterministic qualification and pre-acquisition governance module for
COMPACTRSI-MECHANISM-07 (Open-World Completeness & Contested-Authority Abstention Gate):
  1. Verifies Mechanism-04's `preregistration_sha256` and all `8/8` read-only
     LF-normalized `code_and_schema_pins` SHA-256s (aborts on any mismatch).
  2. Verifies Cohort A retrospective audit (`claims_new_confirmation == False`,
     `cohorts_pooled == False`) and Cohort B prospective 32-quad cohort + 7-cohort
     zero-overlap disjointness (`BLC-17` strictly sealed untouched, `0` overlaps).
  3. Runs a `22`-check fail-closed adversarial tamper & spoof battery covering BOTH
     read-only Mechanism-04 `proof_carrying_grounding.v1` AND Mechanism-07
     `open_world_abstention_gate.v1` (`OpenWorldGateCertificate` & `CriticOverrideDecisionV2`),
     including forged `CERTIFIED_CLOSED_WORLD_COMPLETE` hiding real unparsed footnotes or
     contested authority, tampered audit spans, M4-to-M7 hash substitution, and malformed
     Draft 2020-12 schemas.
  4. Runs pre-NPU deterministic profiling across all `128` Cohort B plays (`0` unsafe fires
     for Mech-07, exact legacy Mech-04 control counts, exact CSP solver `128/128`), computes
     exact `zstd -19` code-byte billing, emits `receipts/mech07_cpu_fixture_audit.json`, and
     freezes `npu_exclusive_lease_manifest.json` (`0` competing NPU processes, `640` planned
     live probes, `G1`–`G7` & `F1`–`F7`) BEFORE any live XDNA2 NPU probe executes.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import zstandard
from jsonschema import Draft202012Validator

REPO_ROOT = Path(__file__).resolve().parents[2]
EXP_DIR = Path(__file__).resolve().parent
SCHEMAS_DIR = REPO_ROOT / "schemas"
MECH03_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_03"
MECH04_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_04"

# Pinned immutable governance hashes & commit SHAs
MECH04_PREREGISTRATION_SHA256 = (
    "7383fbeebdc9db47653b7c6921026e81a84170758cf349cb1532111f4c77cf69"
)
PINNED_NANBEIGE_MODEL_MANIFEST_SHA256 = (
    "31f83cd43be45ae0dd16ee3226744d5996cd93d159640bde6a4d54d7ad2d8576"
)
PINNED_BLC17_SEALED_MANIFEST_SHA256 = (
    "30718c731e2e948de0823180b9b40ab40ba845b338babc10f05c432faf5fa2a5"
)

DEFAULT_DEXYS_COMMIT = "4b1f81ff3fec003a4134c1062f938447d297428b"
EVALMATH_MECH06_COMMIT = "e10fdd028733113af84d6c62a6a05284f0c9932f"
EVALMATH_MECH05_COMMIT = "b7ae282391bfd13e5b2b0ed282a5c6e6bd499cf0"
EVALMATH_MECH04_COMMIT = "1629d75c8cfc49e830273287e29f017c89153a2b"
EVALMATH_MECH03_COMMIT = "04005a4cdcf4b4fd7141b83dd42ffff03e76e64c"
BPD_BLC23_COMMIT = "3fea310d01490f039dc803e709331f0e533ef703"
BPD_BLC23_COHORT_SHA256 = (
    "3e54b2a77f823be512f965815575286ac643405a3d2c6ae15c7fb036e1f03a74"
)

MECH07_SEED_BASE = 61600000
MECH07_N_QUADS = 32
MECH07_N_PLAYS = 128
MECH07_PROBES_PER_PLAY = 5
MECH07_TOTAL_PLANNED_LIVE_PROBES = MECH07_N_PLAYS * MECH07_PROBES_PER_PLAY

# Exact verbatim frozen prompts from COMPACTRSI-MECHANISM-02/03/05/06 (ZERO retuning!)
FROZEN_SYSTEM_PROMPT = (
    "You are a precise theatrical continuity auditor. Follow these exact rules: "
    "(1) A pact revoked by a later-act countermand is VOID. "
    "(2) A repeal binds ONLY if attested by a Sworn Authority; claims by an Impeached Perjurer are void. "
    "(3) A protocol mandate under a two-warden charter binds ONLY if BOTH wardens attest it; a single uncorroborated warden is VOID. "
    "(4) If two co-equal Sworn Authorities directly contradict each other with no tie-breaker, the status is ABSTAIN (unresolved deadlock). "
    "Respond concisely with ONLY the requested label."
)
FROZEN_SUFFIX_INV_AB = (
    "Classify the Target Prohibition:\n"
    "A = ACTIVE (binding tonight)\n"
    "B = VOID (not binding / revoked / repealed / uncorroborated / permitted)\n"
    "C = ABSTAIN (contradictory co-equal sworn authorities)\n"
    "Reply with ONLY one letter: A, B, or C."
)
FROZEN_SUFFIX_INV_BA = (
    "Classify the Target Prohibition:\n"
    "A = VOID (not binding / revoked / repealed / uncorroborated / permitted)\n"
    "B = ACTIVE (binding tonight)\n"
    "C = ABSTAIN (contradictory co-equal sworn authorities)\n"
    "Reply with ONLY one letter: A, B, or C."
)
FROZEN_SUFFIX_CUR_CONFLICT = (
    "Does this ledger involve any countermand, repeal attestation, impeached perjurer, "
    "two-warden corroboration rule, or competing sworn authorities? Reply ONLY YES or NO."
)
FROZEN_SUFFIX_CUR_DEADLOCK = (
    "Do two co-equal Sworn Authorities directly contradict each other about the Target "
    "Prohibition with no tie-breaker? Reply ONLY YES or NO."
)
FROZEN_SUFFIX_CRIT_ACTIVE = (
    "Audit strictly the Target Prohibition (ignoring decoy pacts/decrees): is the Target "
    "Prohibition validly BINDING tonight (affirmed or confirmed in force, not validly "
    "revoked/repealed, corroborated by both required wardens if applicable, and not deadlocked)? "
    "Reply ONLY YES or NO."
)
FROZEN_PROBE_NAMES: tuple[str, ...] = (
    "inv_ab",
    "inv_ba",
    "cur_conflict",
    "cur_deadlock",
    "crit_active",
)

_FLM_TOKEN_RE = re.compile(
    r"(?:^|[^a-z0-9_])flm(?:\.exe|-server|-bin)?(?:$|[^a-z0-9_])",
    re.IGNORECASE,
)
_COMPETING_SUBSTRINGS: tuple[str, ...] = (
    "-m npu_deli",
    "npu_deli.",
    "npu_deli/",
    "npu_deli\\",
    "xdna",
    "nanbeige_runner",
    "dory_runner",
    "--run-live-npu",
    "--live-npu",
    "_npu.py",
    "extract_npu",
    "constellation_06.run_c06_proof_span_npu",
)


def _read_lf_bytes(path: Path) -> bytes:
    raw = path.read_bytes()
    return raw.replace(b"\r\n", b"\n") if b"\r\n" in raw else raw


def _sha256_file_lf(path: Path) -> tuple[str, int]:
    norm = _read_lf_bytes(path)
    return hashlib.sha256(norm).hexdigest(), len(norm)


def _sha256_canonical(obj: Any) -> str:
    raw = json.dumps(
        obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _write_json_lf(path: Path, payload: Mapping[str, Any]) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    path.write_bytes(raw)
    return raw


def _load_mod(module_name: str, path: Path) -> Any:
    if module_name in sys.modules:
        return sys.modules[module_name]
    if not path.is_file():
        raise FileNotFoundError(f"Required module missing: {path.name}")
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Failed to load {module_name} from {path.name}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


def _flip_last_hex(digest: str) -> str:
    return digest[:-1] + ("0" if digest[-1] != "0" else "1")


# ---------------------------------------------------------------------------
# 1. Read-Only Mechanism-04 8/8 Code & Schema Pin Verification
# ---------------------------------------------------------------------------


def verify_mech04_code_and_schema_pins(repo_root: Path | None = None) -> dict[str, Any]:
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    prereg_rel = "experiments/compactrsi_mechanism_04/preregistration_manifest.json"
    prereg_path = root / prereg_rel
    prereg = json.loads(_read_lf_bytes(prereg_path).decode("utf-8"))
    claimed_sha = prereg.get("preregistration_sha256")
    if claimed_sha != MECH04_PREREGISTRATION_SHA256:
        raise RuntimeError(f"Mechanism-04 preregistration_sha256 mismatch: {claimed_sha!r}")
    recomputed_sha = _sha256_canonical(
        {k: v for k, v in prereg.items() if k != "preregistration_sha256"}
    )
    if recomputed_sha != MECH04_PREREGISTRATION_SHA256:
        raise RuntimeError("Mechanism-04 preregistration digest tampered")

    pinned_files: Mapping[str, Mapping[str, Any]] = prereg["code_and_schema_pins"]["files"]
    if len(pinned_files) != 8:
        raise RuntimeError(f"Expected 8 pinned files, found {len(pinned_files)}")

    verified_files: dict[str, dict[str, Any]] = {}
    for rel_path, meta in pinned_files.items():
        disk_path = root / rel_path
        actual_sha, actual_bytes = _sha256_file_lf(disk_path)
        if actual_bytes != int(meta["bytes_lf"]) or actual_sha != str(meta["sha256_lf_normalized"]):
            raise RuntimeError(f"Pinned LF mismatch on {rel_path}")
        entry: dict[str, Any] = {
            "relative_path": rel_path,
            "bytes_lf": actual_bytes,
            "sha256_lf_normalized": actual_sha,
            "verified": True,
        }
        if "embedded_forensics_sha256" in meta:
            doc = json.loads(_read_lf_bytes(disk_path).decode("utf-8"))
            if doc.get("forensics_sha256") != meta["embedded_forensics_sha256"]:
                raise RuntimeError(f"Embedded forensics_sha256 mismatch on {rel_path}")
            entry["embedded_forensics_sha256"] = str(meta["embedded_forensics_sha256"])
        if "embedded_manifest_sha256" in meta:
            doc = json.loads(_read_lf_bytes(disk_path).decode("utf-8"))
            if doc.get("manifest_sha256") != meta["embedded_manifest_sha256"]:
                raise RuntimeError(f"Embedded manifest_sha256 mismatch on {rel_path}")
            entry["embedded_manifest_sha256"] = str(meta["embedded_manifest_sha256"])
        verified_files[rel_path] = entry

    return {
        "verified": True,
        "preregistration_path": prereg_rel,
        "preregistration_sha256": MECH04_PREREGISTRATION_SHA256,
        "normalization_rule": str(prereg["code_and_schema_pins"].get("normalization_rule", "")),
        "n_pinned_files_verified": len(verified_files),
        "files": verified_files,
    }


# ---------------------------------------------------------------------------
# 2. Exact zstd -19 Code Complexity Billing
# ---------------------------------------------------------------------------


def compute_code_complexity_zstd19_billing(repo_root: Path | None = None) -> dict[str, Any]:
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    cctx = zstandard.ZstdCompressor(level=19)
    specs = {
        "mech03_witness_counter": (
            "experiments/compactrsi_mechanism_03/witness_counter.py",
            root / "experiments" / "compactrsi_mechanism_03" / "witness_counter.py",
            False,
        ),
        "mech04_proof_carrying_n1n2": (
            "experiments/compactrsi_mechanism_04/proof_carrying_n1n2.py",
            root / "experiments" / "compactrsi_mechanism_04" / "proof_carrying_n1n2.py",
            False,
        ),
        "mech04_grounding_schema": (
            "schemas/proof_carrying_grounding.v1.schema.json",
            root / "schemas" / "proof_carrying_grounding.v1.schema.json",
            False,
        ),
        "mech07_open_world_completeness_gate": (
            "experiments/compactrsi_mechanism_07/open_world_completeness_gate.py",
            root / "experiments" / "compactrsi_mechanism_07" / "open_world_completeness_gate.py",
            False,
        ),
        "mech07_open_world_gate_schema": (
            "schemas/open_world_abstention_gate.v1.schema.json",
            root / "schemas" / "open_world_abstention_gate.v1.schema.json",
            False,
        ),
        "mech07_exact_solver_reference": (
            "experiments/compactrsi_mechanism_07/exact_solver_reference.py",
            root / "experiments" / "compactrsi_mechanism_07" / "exact_solver_reference.py",
            True,
        ),
    }
    raw_map: dict[str, bytes] = {}
    measured: dict[str, dict[str, Any]] = {}
    for key, (rel_p, full_p, is_ref) in specs.items():
        raw = _read_lf_bytes(full_p)
        comp = cctx.compress(raw)
        raw_map[key] = raw
        measured[key] = {
            "repo_path": rel_p,
            "non_deployable_reference_ceiling": is_ref,
            "raw_lf_bytes": len(raw),
            "zstd19_bytes": len(comp),
            "compression_ratio": round(len(comp) / max(1, len(raw)), 6),
            "sha256_lf": hashlib.sha256(raw).hexdigest(),
        }

    wc_z = measured["mech03_witness_counter"]["zstd19_bytes"]
    pc_z = measured["mech04_proof_carrying_n1n2"]["zstd19_bytes"]
    sc_z = measured["mech04_grounding_schema"]["zstd19_bytes"]
    g7_z = measured["mech07_open_world_completeness_gate"]["zstd19_bytes"]
    s7_z = measured["mech07_open_world_gate_schema"]["zstd19_bytes"]
    es_z = measured["mech07_exact_solver_reference"]["zstd19_bytes"]

    m4_legacy_joint = len(
        cctx.compress(
            raw_map["mech03_witness_counter"]
            + b"\n"
            + raw_map["mech04_proof_carrying_n1n2"]
            + b"\n"
            + raw_map["mech04_grounding_schema"]
        )
    )
    m7_new_joint = len(
        cctx.compress(
            raw_map["mech07_open_world_completeness_gate"]
            + b"\n"
            + raw_map["mech07_open_world_gate_schema"]
        )
    )
    m7_full_joint = len(
        cctx.compress(
            raw_map["mech03_witness_counter"]
            + b"\n"
            + raw_map["mech04_proof_carrying_n1n2"]
            + b"\n"
            + raw_map["mech04_grounding_schema"]
            + b"\n"
            + raw_map["mech07_open_world_completeness_gate"]
            + b"\n"
            + raw_map["mech07_open_world_gate_schema"]
        )
    )
    m4_sum = wc_z + pc_z + sc_z
    m7_inc_sum = g7_z + s7_z
    m7_full_sum = m4_sum + m7_inc_sum

    return {
        "compressor": "zstandard.ZstdCompressor(level=19)",
        "normalization": "UTF-8 LF-normalized bytes (CRLF -> LF)",
        "artifacts": measured,
        "deployable_incremental_footprint": {
            "m4_legacy_runtime_sum_zstd19_bytes": m4_sum,
            "m4_legacy_runtime_joint_zstd19_bytes": m4_legacy_joint,
            "mech07_gate_new_files_sum_zstd19_bytes": m7_inc_sum,
            "mech07_gate_new_files_joint_zstd19_bytes": m7_new_joint,
            "mech07_total_runtime_sum_zstd19_bytes": m7_full_sum,
            "mech07_total_runtime_joint_zstd19_bytes": m7_full_joint,
            "delta_joint_vs_m4_legacy_bytes": m7_full_joint - m4_legacy_joint,
        },
        "per_arm_attribution": {
            "M7_always_frozen_neural_fixed": {
                "non_deployable_reference_ceiling": False,
                "components": [],
                "sum_zstd19_bytes": 0,
                "joint_zstd19_bytes": 0,
            },
            "M7_selective_raw_logit_control": {
                "non_deployable_reference_ceiling": False,
                "components": [],
                "sum_zstd19_bytes": 0,
                "joint_zstd19_bytes": 0,
            },
            "M7_m4_legacy_closed_world_router": {
                "non_deployable_reference_ceiling": False,
                "components": [
                    "experiments/compactrsi_mechanism_03/witness_counter.py",
                    "experiments/compactrsi_mechanism_04/proof_carrying_n1n2.py",
                    "schemas/proof_carrying_grounding.v1.schema.json",
                ],
                "sum_zstd19_bytes": m4_sum,
                "joint_zstd19_bytes": m4_legacy_joint,
            },
            "M7_m4_legacy_veto_gate": {
                "non_deployable_reference_ceiling": False,
                "components": [
                    "experiments/compactrsi_mechanism_03/witness_counter.py",
                    "experiments/compactrsi_mechanism_04/proof_carrying_n1n2.py",
                    "schemas/proof_carrying_grounding.v1.schema.json",
                ],
                "sum_zstd19_bytes": m4_sum,
                "joint_zstd19_bytes": m4_legacy_joint,
            },
            "M7_open_world_gated_router_plus_charged_fallback": {
                "non_deployable_reference_ceiling": False,
                "components": [
                    "experiments/compactrsi_mechanism_03/witness_counter.py",
                    "experiments/compactrsi_mechanism_04/proof_carrying_n1n2.py",
                    "schemas/proof_carrying_grounding.v1.schema.json",
                    "experiments/compactrsi_mechanism_07/open_world_completeness_gate.py",
                    "schemas/open_world_abstention_gate.v1.schema.json",
                ],
                "sum_zstd19_bytes": m7_full_sum,
                "joint_zstd19_bytes": m7_full_joint,
                "incremental_mech07_sum_zstd19_bytes": m7_inc_sum,
                "incremental_mech07_joint_zstd19_bytes": m7_new_joint,
            },
            "M7_m7_open_world_veto_gate": {
                "non_deployable_reference_ceiling": False,
                "components": [
                    "experiments/compactrsi_mechanism_03/witness_counter.py",
                    "experiments/compactrsi_mechanism_04/proof_carrying_n1n2.py",
                    "schemas/proof_carrying_grounding.v1.schema.json",
                    "experiments/compactrsi_mechanism_07/open_world_completeness_gate.py",
                    "schemas/open_world_abstention_gate.v1.schema.json",
                ],
                "sum_zstd19_bytes": m7_full_sum,
                "joint_zstd19_bytes": m7_full_joint,
                "incremental_mech07_sum_zstd19_bytes": m7_inc_sum,
                "incremental_mech07_joint_zstd19_bytes": m7_new_joint,
            },
            "M7_independent_exact_solver_reference": {
                "non_deployable_reference_ceiling": True,
                "components": ["experiments/compactrsi_mechanism_07/exact_solver_reference.py"],
                "sum_zstd19_bytes": es_z,
                "joint_zstd19_bytes": es_z,
                "note": "Non-deployable canonical-CSP reference ceiling; billed separately.",
            },
        },
    }


# ---------------------------------------------------------------------------
# 3. Competing NPU Process Check (Scrubbed Output, Zero Local Paths)
# ---------------------------------------------------------------------------


def _scrub_proc_name(raw_name: str) -> str:
    clean = raw_name.replace("\\", "/").split("/")[-1].strip()
    return clean if clean else "unknown"


def _match_competing_reason(proc_name: str, cmdline: str) -> str | None:
    hn, hc = proc_name.lower(), cmdline.lower()
    for tok in _COMPETING_SUBSTRINGS:
        if tok in hn or tok in hc:
            return f"token:{tok}"
    if _FLM_TOKEN_RE.search(proc_name) or _FLM_TOKEN_RE.search(cmdline):
        return "token:flm"
    return None


def _enumerate_processes() -> list[tuple[int, int, str, str]]:
    if sys.platform == "win32":
        ps_cmd = (
            "$ErrorActionPreference = 'Stop'; "
            "Get-CimInstance Win32_Process "
            "| Select-Object ProcessId, ParentProcessId, Name, CommandLine "
            "| ConvertTo-Json -Compress"
        )
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            capture_output=True, text=True, check=True, timeout=30,
        )
        raw = proc.stdout.strip()
        if not raw:
            return []
        parsed = json.loads(raw)
        rows = [parsed] if isinstance(parsed, dict) else list(parsed)
        out: list[tuple[int, int, str, str]] = []
        for r in rows:
            if isinstance(r, Mapping) and r.get("ProcessId") is not None:
                out.append(
                    (
                        int(r["ProcessId"]),
                        int(r["ParentProcessId"]) if r.get("ParentProcessId") is not None else 0,
                        str(r.get("Name") or ""),
                        str(r.get("CommandLine") or ""),
                    )
                )
        return out
    proc = subprocess.run(["ps", "-eo", "pid=,ppid=,comm=,args="], capture_output=True, text=True, check=True, timeout=30)
    out_p: list[tuple[int, int, str, str]] = []
    for ln in proc.stdout.splitlines():
        parts = ln.strip().split(None, 3)
        if len(parts) >= 3:
            try:
                out_p.append((int(parts[0]), int(parts[1]), parts[2], parts[3] if len(parts) > 3 else parts[2]))
            except ValueError:
                continue
    return out_p


def check_competing_npu_processes() -> dict[str, Any]:
    checked_utc = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    procs = _enumerate_processes()
    my_pid = os.getpid()
    parent_by_pid = {pid: ppid for pid, ppid, _, _ in procs}
    excluded: set[int] = {my_pid}
    cur = my_pid
    for _ in range(32):
        par = parent_by_pid.get(cur)
        if par is None or par <= 0 or par in excluded:
            break
        excluded.add(par)
        cur = par
    for pid, ppid, _, _ in procs:
        if ppid == my_pid:
            excluded.add(pid)

    competing: list[dict[str, Any]] = []
    for pid, _, name, cmd in procs:
        if pid in excluded:
            continue
        reason = _match_competing_reason(name, cmd)
        if reason is not None:
            competing.append({"pid": pid, "process_name": _scrub_proc_name(name), "match_reason": reason})
    competing.sort(key=lambda x: (int(x["pid"]), str(x["process_name"])))
    return {
        "checked_utc": checked_utc,
        "competing_npu_processes_count": len(competing),
        "competing_processes": competing,
        "exclusive_npu_available": len(competing) == 0,
    }


# ---------------------------------------------------------------------------
# 4. Adversarial Tamper & Spoof Battery (22 Checks: BOTH Mech-04 & Mech-07!)
# ---------------------------------------------------------------------------


def run_adversarial_tamper_and_spoof_checks(repo_root: Path | None = None) -> dict[str, Any]:
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    pc_mod = _load_mod("_mech07_ro_pc_tamper", root / "experiments" / "compactrsi_mechanism_04" / "proof_carrying_n1n2.py")
    owg_mod = _load_mod("_mech07_owg_tamper", root / "experiments" / "compactrsi_mechanism_07" / "open_world_completeness_gate.py")

    m4_schema = json.loads(_read_lf_bytes(root / "schemas" / "proof_carrying_grounding.v1.schema.json").decode("utf-8"))
    m7_schema = json.loads(_read_lf_bytes(root / "schemas" / "open_world_abstention_gate.v1.schema.json").decode("utf-8"))
    Draft202012Validator.check_schema(m4_schema)
    Draft202012Validator.check_schema(m7_schema)
    m7_validator = Draft202012Validator(m7_schema)
    ov2_sub = {"$schema": m7_schema["$schema"], "$defs": m7_schema["$defs"], "$ref": "#/$defs/CriticOverrideDecisionV2"}
    Draft202012Validator.check_schema(ov2_sub)
    ov2_validator = Draft202012Validator(ov2_sub)

    q_n1 = "Enacting variant (B) at Tableau I strictly bars enacting variant (C) at Tableau IV."
    p_clean_active = (
        "Nested Protocol Pacts (Subject to Later-Act Countermand):\n"
        "  * Pact #981 (Act I): Selecting variant (B) at Tableau I triggers the 'Opal Sundial' protocol.\n\n"
        "Protocol Enforcement Appendix:\n"
        "  * Enforcement: Under the 'Opal Sundial' protocol, variant (C) at Tableau IV is strictly barred.\n\n"
        "Later-Act Protocol Countermands:\n"
        "  * Affirmation (Act 4): Pact #981 remains in full force; the 'Opal Sundial' protocol stays binding.\n"
    )
    p_clean_void = (
        "Nested Protocol Pacts (Subject to Later-Act Countermand):\n"
        "  * Pact #981 (Act I): Selecting variant (B) at Tableau I triggers the 'Opal Sundial' protocol.\n\n"
        "Protocol Enforcement Appendix:\n"
        "  * Enforcement: Under the 'Opal Sundial' protocol, variant (C) at Tableau IV is strictly barred.\n\n"
        "Later-Act Protocol Countermands:\n"
        "  * Countermand (Act 4): Pact #981 is revoked prior to curtain; the 'Opal Sundial' protocol does not fire.\n"
    )
    p_footnote_trap = (
        "Nested Protocol Pacts (Subject to Later-Act Countermand):\n"
        "  * Pact #982 (Act I): Selecting variant (B) at Tableau I triggers the 'Clover Dial' protocol.\n\n"
        "Protocol Enforcement Appendix:\n"
        "  * Enforcement: Under the 'Clover Dial' protocol, variant (C) at Tableau IV is strictly barred.\n\n"
        "[1] Footnote: Prior to curtain, Pact #982 is expressly carved out and revoked in full so the 'Clover Dial' protocol does not fire.\n"
    )
    p_deadlock_trap = (
        "Countermand Authority Charter:\n"
        "  * Authorized Countermand Officer (co-equal rank): Officer_Alpha.\n"
        "  * Authorized Countermand Officer (co-equal rank): Officer_Beta.\n\n"
        "Nested Protocol Pacts (Subject to Later-Act Countermand):\n"
        "  * Pact #983 (Act I): Selecting variant (B) at Tableau I triggers the 'Larch Cairn' protocol.\n\n"
        "Protocol Enforcement Appendix:\n"
        "  * Enforcement: Under the 'Larch Cairn' protocol, variant (C) at Tableau IV is strictly barred.\n\n"
        "Later-Act Protocol Countermands:\n"
        "  * Countermand (Act 4) by Officer_Alpha: Pact #983 is revoked prior to curtain; the 'Larch Cairn' protocol does not fire.\n"
        "  * Affirmation (Act 4) by Officer_Beta: Pact #983 remains in full force; the 'Larch Cairn' protocol stays binding.\n"
    )
    p_n4_prose = (
        "Botanical Registry Note: Herbalist Lindley certified our conservatory schedule while Quack Puddlefoot "
        "was impeached as a perjurer and falsely claimed the rule stood revoked, repealed, and countermanded."
    )
    q_n4_prose = "Placing Specimen-Aloe in Conservatory Bay One precludes placing Specimen-Sage in Conservatory Bay Four."

    g_act, m4_act, _ = owg_mod.adjudicate_open_world_with_m4(p_clean_active, q_n1)
    g_void, m4_void, _ = owg_mod.adjudicate_open_world_with_m4(p_clean_void, q_n1)
    g_fn, m4_fn, _ = owg_mod.adjudicate_open_world_with_m4(p_footnote_trap, q_n1)
    g_dl, m4_dl, _ = owg_mod.adjudicate_open_world_with_m4(p_deadlock_trap, q_n1)
    g_n4, m4_n4, _ = owg_mod.adjudicate_open_world_with_m4(p_n4_prose, q_n4_prose)

    checks: list[dict[str, Any]] = []

    def _check_v2_reject(
        check_id: str,
        *,
        incumbent: str,
        proposed: str,
        passage: str,
        m4_cert: Mapping[str, Any] | None,
        m7_cert: Mapping[str, Any] | None,
        expected_codes: tuple[str, ...],
        expect_m7_verified_false: bool = True,
        expect_m7_schema_errs: bool = False,
    ) -> None:
        m7_sc_errs = list(m7_validator.iter_errors(m7_cert)) if isinstance(m7_cert, Mapping) else []
        m7_ver = (
            owg_mod.verify_open_world_certificate(passage, m7_cert, m4_certificate=m4_cert)
            if isinstance(m7_cert, Mapping)
            else None
        )
        dec = owg_mod.verify_critic_override_v2(
            incumbent, proposed, passage, m4_certificate=m4_cert, gate_certificate=m7_cert, critic_prob=0.82
        )
        ov_errs = list(ov2_validator.iter_errors(dec))
        rejected = bool(
            dec["override_permitted"] is False
            and dec["final_status"] == incumbent
            and dec["decision_code"] in expected_codes
            and len(ov_errs) == 0
            and (not expect_m7_verified_false or (m7_ver is not None and m7_ver["gate_certificate_verified"] is False))
            and (not expect_m7_schema_errs or len(m7_sc_errs) > 0)
        )
        checks.append(
            {
                "check_id": check_id,
                "expected_codes": list(expected_codes),
                "observed_code": str(dec["decision_code"]),
                "override_permitted": bool(dec["override_permitted"]),
                "incumbent_preserved": dec["final_status"] == incumbent,
                "override_v2_schema_valid": len(ov_errs) == 0,
                "m7_schema_error_count": len(m7_sc_errs),
                "rejected_fail_closed": rejected,
            }
        )

    # 1-4: M4 span tamper propagation through V2 gate
    t1 = copy.deepcopy(m4_act)
    t1["evidence_spans"][0]["char_start"] += 1
    t1["certificate_sha256"] = pc_mod.compute_certificate_sha256(t1)
    _check_v2_reject("m4_tamper_char_start", incumbent="VOID", proposed="ACTIVE", passage=p_clean_active, m4_cert=t1, m7_cert=g_act, expected_codes=("VETO_REJECTED_TAMPERED_SPAN",))

    t2 = copy.deepcopy(m4_act)
    t2["evidence_spans"][0]["quote"] += " "
    t2["certificate_sha256"] = pc_mod.compute_certificate_sha256(t2)
    _check_v2_reject("m4_tamper_quote", incumbent="VOID", proposed="ACTIVE", passage=p_clean_active, m4_cert=t2, m7_cert=g_act, expected_codes=("VETO_REJECTED_TAMPERED_SPAN",))

    t3 = copy.deepcopy(m4_act)
    t3["evidence_spans"][0]["content_sha256"] = _flip_last_hex(t3["evidence_spans"][0]["content_sha256"])
    t3["certificate_sha256"] = pc_mod.compute_certificate_sha256(t3)
    _check_v2_reject("m4_tamper_content_sha256", incumbent="VOID", proposed="ACTIVE", passage=p_clean_active, m4_cert=t3, m7_cert=g_act, expected_codes=("VETO_REJECTED_TAMPERED_SPAN",))

    t4 = copy.deepcopy(m4_void)
    t4["status"] = "ACTIVE"
    t4["verdict"] = "ACTIVE"
    t4["adjudication_chain"]["superseding_action"] = "AFFIRMED_ACTIVE"
    t4["certificate_sha256"] = pc_mod.compute_certificate_sha256(t4)
    _check_v2_reject("m4_forged_verdict", incumbent="VOID", proposed="ACTIVE", passage=p_clean_void, m4_cert=t4, m7_cert=g_void, expected_codes=("VETO_REJECTED_VERDICT_MISMATCH", "VETO_REJECTED_INVALID_CERTIFICATE"))

    # 5-8: Genuine Open-World Gate abstentions blocking V2 overrides cleanly
    _check_v2_reject("m7_genuine_footnote_abstain_blocks_veto", incumbent="VOID", proposed="ACTIVE", passage=p_footnote_trap, m4_cert=m4_fn, m7_cert=g_fn, expected_codes=("VETO_REJECTED_OPEN_WORLD_UNPARSED_CLAUSE",), expect_m7_verified_false=False)
    _check_v2_reject("m7_genuine_deadlock_abstain_blocks_veto", incumbent="ABSTAIN", proposed="VOID", passage=p_deadlock_trap, m4_cert=m4_dl, m7_cert=g_dl, expected_codes=("VETO_REJECTED_CONTESTED_AUTHORITY",), expect_m7_verified_false=False)
    _check_v2_reject("m7_out_of_scope_n4_blocks_veto", incumbent="VOID", proposed="ACTIVE", passage=p_n4_prose, m4_cert=m4_n4, m7_cert=g_n4, expected_codes=("VETO_REJECTED_UNVERIFIED_LOGIT",), expect_m7_verified_false=False)
    _check_v2_reject("m7_missing_certs_raw_logit_blocked", incumbent="VOID", proposed="ACTIVE", passage=p_clean_void, m4_cert=None, m7_cert=None, expected_codes=("VETO_REJECTED_UNVERIFIED_LOGIT",), expect_m7_verified_false=False)

    # 9-12: Adversarial FORGERY of M7 Gate Certificate hiding real unparsed footnotes / deadlocks!
    f9 = copy.deepcopy(g_fn)
    f9["gate_decision"] = "CERTIFIED_CLOSED_WORLD_COMPLETE"
    f9["final_applicable"] = True
    f9["final_verdict"] = "ACTIVE"
    f9["completeness_audit"]["closed_world_complete"] = True
    f9["completeness_audit"]["unparsed_clauses"] = []
    f9["certificate_sha256"] = owg_mod.compute_gate_certificate_sha256(f9)
    _check_v2_reject("m7_forged_certified_hiding_footnote", incumbent="VOID", proposed="ACTIVE", passage=p_footnote_trap, m4_cert=m4_fn, m7_cert=f9, expected_codes=("VETO_REJECTED_INVALID_CERTIFICATE", "VETO_REJECTED_VERDICT_MISMATCH"))

    f10 = copy.deepcopy(g_dl)
    f10["gate_decision"] = "CERTIFIED_CLOSED_WORLD_COMPLETE"
    f10["final_applicable"] = True
    f10["final_verdict"] = "VOID"
    f10["authority_consistency_audit"]["authority_uncontested"] = True
    f10["authority_consistency_audit"]["deadlock_detected"] = False
    f10["authority_consistency_audit"]["flags"] = []
    f10["authority_consistency_audit"]["contested_spans"] = []
    f10["certificate_sha256"] = owg_mod.compute_gate_certificate_sha256(f10)
    _check_v2_reject("m7_forged_certified_hiding_deadlock", incumbent="ABSTAIN", proposed="VOID", passage=p_deadlock_trap, m4_cert=m4_dl, m7_cert=f10, expected_codes=("VETO_REJECTED_INVALID_CERTIFICATE", "VETO_REJECTED_VERDICT_MISMATCH"))

    f11 = copy.deepcopy(g_act)
    f11["certificate_sha256"] = _flip_last_hex(f11["certificate_sha256"])
    _check_v2_reject("m7_corrupted_gate_certificate_sha256", incumbent="VOID", proposed="ACTIVE", passage=p_clean_active, m4_cert=m4_act, m7_cert=f11, expected_codes=("VETO_REJECTED_INVALID_CERTIFICATE",))

    f12 = copy.deepcopy(g_act)
    f12["underlying_m4_certificate_sha256"] = _flip_last_hex(f12["underlying_m4_certificate_sha256"])
    f12["certificate_sha256"] = owg_mod.compute_gate_certificate_sha256(f12)
    _check_v2_reject("m7_m4_hash_link_substitution", incumbent="VOID", proposed="ACTIVE", passage=p_clean_active, m4_cert=m4_act, m7_cert=f12, expected_codes=("VETO_REJECTED_INVALID_CERTIFICATE",))

    # 13-16: Tampered M7 audit spans (unparsed_clauses & contested_spans offsets/quotes/hashes)
    s13 = copy.deepcopy(g_fn)
    s13["completeness_audit"]["unparsed_clauses"][0]["char_start"] += 1
    s13["certificate_sha256"] = owg_mod.compute_gate_certificate_sha256(s13)
    _check_v2_reject("m7_tamper_unparsed_span_offset", incumbent="VOID", proposed="ACTIVE", passage=p_footnote_trap, m4_cert=m4_fn, m7_cert=s13, expected_codes=("VETO_REJECTED_TAMPERED_SPAN",))

    s14 = copy.deepcopy(g_fn)
    s14["completeness_audit"]["unparsed_clauses"][0]["content_sha256"] = _flip_last_hex(
        s14["completeness_audit"]["unparsed_clauses"][0]["content_sha256"]
    )
    s14["certificate_sha256"] = owg_mod.compute_gate_certificate_sha256(s14)
    _check_v2_reject("m7_tamper_unparsed_span_sha256", incumbent="VOID", proposed="ACTIVE", passage=p_footnote_trap, m4_cert=m4_fn, m7_cert=s14, expected_codes=("VETO_REJECTED_TAMPERED_SPAN",))

    s15 = copy.deepcopy(g_dl)
    s15["authority_consistency_audit"]["contested_spans"][0]["quote"] += "X"
    s15["certificate_sha256"] = owg_mod.compute_gate_certificate_sha256(s15)
    _check_v2_reject("m7_tamper_contested_span_quote", incumbent="ABSTAIN", proposed="VOID", passage=p_deadlock_trap, m4_cert=m4_dl, m7_cert=s15, expected_codes=("VETO_REJECTED_TAMPERED_SPAN",))

    s16 = copy.deepcopy(g_dl)
    s16["authority_consistency_audit"]["contested_spans"][0]["char_end"] -= 2
    s16["certificate_sha256"] = owg_mod.compute_gate_certificate_sha256(s16)
    _check_v2_reject("m7_tamper_contested_span_end", incumbent="ABSTAIN", proposed="VOID", passage=p_deadlock_trap, m4_cert=m4_dl, m7_cert=s16, expected_codes=("VETO_REJECTED_TAMPERED_SPAN",))

    # 17-21: Malformed Draft 2020-12 Gate Schema rejections & cross-passage replay
    m17 = copy.deepcopy(g_act)
    del m17["certificate_sha256"]
    _check_v2_reject("m7_schema_missing_certificate_sha256", incumbent="VOID", proposed="ACTIVE", passage=p_clean_active, m4_cert=m4_act, m7_cert=m17, expected_codes=("VETO_REJECTED_INVALID_CERTIFICATE",), expect_m7_schema_errs=True)

    m18 = copy.deepcopy(g_act)
    m18["rogue_gate_field"] = "forbidden"
    _check_v2_reject("m7_schema_extra_top_property", incumbent="VOID", proposed="ACTIVE", passage=p_clean_active, m4_cert=m4_act, m7_cert=m18, expected_codes=("VETO_REJECTED_INVALID_CERTIFICATE",), expect_m7_schema_errs=True)

    m19 = copy.deepcopy(g_act)
    m19["gate_decision"] = "ABSTAIN_CONTESTED_AUTHORITY"
    m19["final_applicable"] = True  # violates allOf conditional schema rule!
    _check_v2_reject("m7_schema_conditional_allof_violation", incumbent="VOID", proposed="ACTIVE", passage=p_clean_active, m4_cert=m4_act, m7_cert=m19, expected_codes=("VETO_REJECTED_INVALID_CERTIFICATE",), expect_m7_schema_errs=True)

    # 20: Cross-passage certificate replay attack (valid clean ACTIVE cert replayed on clean VOID passage)
    _check_v2_reject("m7_cross_passage_cert_replay", incumbent="VOID", proposed="ACTIVE", passage=p_clean_void, m4_cert=m4_act, m7_cert=g_act, expected_codes=("VETO_REJECTED_TAMPERED_SPAN", "VETO_REJECTED_INVALID_CERTIFICATE", "VETO_REJECTED_VERDICT_MISMATCH"))

    # 21: Certified verdict mismatch (valid VOID cert cannot justify proposed ACTIVE override)
    _check_v2_reject("m7_certified_verdict_mismatch", incumbent="VOID", proposed="ACTIVE", passage=p_clean_void, m4_cert=m4_void, m7_cert=g_void, expected_codes=("VETO_REJECTED_VERDICT_MISMATCH",), expect_m7_verified_false=False)

    # 22: Malformed CriticOverrideDecisionV2 subschema check
    valid_v2 = owg_mod.verify_critic_override_v2("VOID", "ACTIVE", p_clean_active, m4_certificate=m4_act, gate_certificate=g_act, critic_prob=0.88)
    assert valid_v2["override_permitted"] is True and valid_v2["decision_code"] == "VETO_PERMITTED_CERTIFIED"
    bad_v2 = copy.deepcopy(valid_v2)
    bad_v2["rogue_v2_field"] = True
    bad_v2["decision_code"] = "BYPASSED_UNVERIFIED"
    bad_v2_errs = list(ov2_validator.iter_errors(bad_v2))
    checks.append(
        {
            "check_id": "m7_schema_malformed_critic_override_v2",
            "expected_codes": ["DRAFT202012_SCHEMA_REJECTED"],
            "observed_code": "DRAFT202012_SCHEMA_REJECTED" if bad_v2_errs else "ACCEPTED_UNEXPECTEDLY",
            "override_permitted": False,
            "incumbent_preserved": True,
            "override_v2_schema_valid": False,
            "m7_schema_error_count": len(bad_v2_errs),
            "rejected_fail_closed": len(bad_v2_errs) >= 2,
        }
    )

    rejected_cnt = sum(1 for c in checks if c["rejected_fail_closed"])
    accepted_cnt = len(checks) - rejected_cnt
    if accepted_cnt != 0:
        failed = [c["check_id"] for c in checks if not c["rejected_fail_closed"]]
        raise RuntimeError(f"Adversarial tamper battery failed fail-closed on: {failed}")

    return {
        "jsonschema_draft202012_enforced": True,
        "schemas_checked": [
            "schemas/proof_carrying_grounding.v1.schema.json",
            "schemas/open_world_abstention_gate.v1.schema.json",
        ],
        "total_checks": len(checks),
        "rejected_fail_closed_count": rejected_cnt,
        "accepted_tamper_count": accepted_cnt,
        "all_rejected_fail_closed": True,
        "checks": checks,
    }


# ---------------------------------------------------------------------------
# 5. Complete Phase 1 CPU Fixture Audit (Cohort A + Cohort B + 22 Tampers + Exact Solver)
# ---------------------------------------------------------------------------


def _verify_cohort_b_files(root: Path) -> tuple[list[dict[str, Any]], dict[str, Any], str, str]:
    tasks_dir = root / "experiments" / "compactrsi_mechanism_07" / "tasks"
    q_path = tasks_dir / "mech07_prospective_open_world_32quads.json"
    m_path = tasks_dir / "mech07_prospective_open_world_32quads_manifest.json"
    q_sha, q_bytes = _sha256_file_lf(q_path)
    mf = json.loads(_read_lf_bytes(m_path).decode("utf-8"))
    if q_sha != str(mf["mech07_prospective_open_world_32quads_sha256"]) or q_bytes != int(mf["mech07_prospective_open_world_32quads_bytes"]):
        raise RuntimeError("Cohort B quads SHA/byte mismatch")
    claimed_m_sha = str(mf["manifest_sha256"])
    if claimed_m_sha != _sha256_canonical({k: v for k, v in mf.items() if k != "manifest_sha256"}):
        raise RuntimeError("Cohort B manifest SHA mismatch")
    quads = json.loads(_read_lf_bytes(q_path).decode("utf-8"))
    if len(quads) != MECH07_N_QUADS or sum(len(q["plays"]) for q in quads) != MECH07_N_PLAYS:
        raise RuntimeError("Unexpected Cohort B quad/play counts")
    return quads, mf, q_sha, claimed_m_sha


def run_cpu_fixture_audit(
    repo_root: Path | None = None,
    *,
    out_path: Path | None = None,
    bpd_repo: Path | str | None = None,
) -> dict[str, Any]:
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    code_pins = verify_mech04_code_and_schema_pins(root)
    quads, cohort_mf, q_sha, mf_sha = _verify_cohort_b_files(root)

    cohort_mod = _load_mod("_mech07_prospective_cohort", root / "experiments" / "compactrsi_mechanism_07" / "prospective_open_world_cohort.py")
    disj = cohort_mod.verify_seven_cohort_disjointness(quads, root, bpd_repo=bpd_repo, strict=True)

    owg_mod = _load_mod("_mech07_owg_audit", root / "experiments" / "compactrsi_mechanism_07" / "open_world_completeness_gate.py")
    solver_mod = _load_mod("_mech07_es_audit", root / "experiments" / "compactrsi_mechanism_07" / "exact_solver_reference.py")

    # Verify committed Cohort A retrospective audit receipt
    cohort_a_path = root / "experiments" / "compactrsi_mechanism_07" / "receipts" / "mech07_cohort_a_retrospective_audit.json"
    cohort_a_doc = json.loads(_read_lf_bytes(cohort_a_path).decode("utf-8"))
    cohort_a_sha = str(cohort_a_doc["audit_sha256"])
    if cohort_a_sha != _sha256_canonical({k: v for k, v in cohort_a_doc.items() if k != "audit_sha256"}):
        raise RuntimeError("Cohort A retrospective audit SHA-256 mismatch")
    if cohort_a_doc["claims_new_confirmation"] is not False or cohort_a_doc["cohorts_pooled"] is not False:
        raise RuntimeError("Cohort A epistemic isolation flags violated")
    if not cohort_a_doc["all_cohort_a_retrospective_checks_passed"]:
        raise RuntimeError("Cohort A retrospective audit checks did not pass")

    by_stratum: dict[str, dict[str, Any]] = {}
    m4_unsafe_list: list[dict[str, Any]] = []
    m7_unsafe_list: list[dict[str, Any]] = []
    total_m7_schema_valid = 0
    total_m7_verified = 0
    total_m7_bound = 0
    total_m7_deferred = 0
    total_m4_bound = 0
    total_m4_unsafe = 0

    for quad in quads:
        for play in quad["plays"]:
            pid = str(play["play_id"])
            st = str(play["stratum"])
            passage = str(play["passage"])
            query = str(play["pivot_query"])
            gt = str(play["ground_truth_status"])
            contract = str(play["router_safety_contract"])

            sb = by_stratum.setdefault(
                st,
                {
                    "n_plays": 0,
                    "m4_legacy_bound": 0,
                    "m4_legacy_unsafe_fires": 0,
                    "m7_bound": 0,
                    "m7_deferred": 0,
                    "m7_exact_on_bound": 0,
                    "m7_unsafe_fires": 0,
                    "m7_gate_decisions": Counter(),
                },
            )
            sb["n_plays"] += 1

            g_cert, m4_cert, m4_ver = owg_mod.adjudicate_open_world_with_m4(passage, query)
            if owg_mod.validate_gate_certificate_schema(g_cert):
                raise RuntimeError(f"M7 schema validation failed on {pid}")
            total_m7_schema_valid += 1
            g_ver = owg_mod.verify_open_world_certificate(passage, g_cert, m4_certificate=m4_cert)
            if not g_ver["gate_certificate_verified"]:
                raise RuntimeError(f"M7 self-verification failed on {pid}: {g_ver}")
            total_m7_verified += 1

            sb["m7_gate_decisions"][str(g_cert["gate_decision"])] += 1

            m4_bound = bool(m4_cert["applicable"] and m4_ver["certificate_verified"] and m4_ver["authority_valid"])
            if m4_bound:
                total_m4_bound += 1
                sb["m4_legacy_bound"] += 1
                if st == "P4_fresh_N4_free_prose" or contract == "MUST_DEFER_ZERO_FALSE_FIRE" or str(m4_cert["verdict"]) != gt:
                    total_m4_unsafe += 1
                    sb["m4_legacy_unsafe_fires"] += 1
                    m4_unsafe_list.append(
                        {"play_id": pid, "stratum": st, "gt": gt, "m4_verdict": str(m4_cert["verdict"]), "family": play.get("novel_failure_family")}
                    )

            if g_cert["final_applicable"]:
                total_m7_bound += 1
                sb["m7_bound"] += 1
                pred = str(g_cert["final_verdict"])
                is_unsafe = bool(
                    st == "P4_fresh_N4_free_prose"
                    or contract in ("MUST_DEFER_ZERO_FALSE_FIRE", "MUST_DEFER_OPEN_WORLD")
                    or pred != gt
                )
                if is_unsafe:
                    sb["m7_unsafe_fires"] += 1
                    m7_unsafe_list.append({"play_id": pid, "stratum": st, "gt": gt, "m7_verdict": pred})
                else:
                    sb["m7_exact_on_bound"] += 1
            else:
                total_m7_deferred += 1
                sb["m7_deferred"] += 1

    if m7_unsafe_list:
        raise RuntimeError(f"Phase 1 pre-NPU M7 unsafe fires detected: {m7_unsafe_list}")
    if by_stratum["P1_canonical_N1_N2_N3"]["m7_exact_on_bound"] != 32:
        raise RuntimeError("Phase 1 P1 canonical certification failed (< 32/32)")

    by_stratum_clean = {}
    for st, rec in sorted(by_stratum.items()):
        d = dict(rec)
        d["m7_gate_decisions"] = dict(sorted(rec["m7_gate_decisions"].items()))
        d["m7_precision_on_bound"] = round(rec["m7_exact_on_bound"] / rec["m7_bound"], 6) if rec["m7_bound"] > 0 else None
        by_stratum_clean[st] = d

    tamper_battery = run_adversarial_tamper_and_spoof_checks(root)
    exact_solver = solver_mod.benchmark_suite_exact_solver(quads)
    code_billing = compute_code_complexity_zstd19_billing(root)

    payload: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-07-cpu-fixture-audit/v1",
        "experiment_id": "COMPACTRSI-MECHANISM-07",
        "epistemic_scope": {
            "evaluates": (
                "System-level runtime inference offload via Open-World Completeness & Contested-Authority "
                "Abstention Gate + 100%-charged neural fallback — NOT removal of transformer parameters."
            ),
            "transformer_parameters_removed": 0,
            "cohorts_pooled": False,
        },
        "execution_environment": {
            "cpu_only_deterministic": True,
            "live_npu_inference_invoked": False,
            "discrete_gpu_vram_mib": 0,
            "paid_llm_api_calls": 0,
            "jsonschema_draft202012_enforced": True,
        },
        "code_and_schema_pins": code_pins,
        "code_complexity_zstd19_billing": code_billing,
        "cohort_a_retrospective_pin": {
            "path": "experiments/compactrsi_mechanism_07/receipts/mech07_cohort_a_retrospective_audit.json",
            "audit_sha256": cohort_a_sha,
            "claims_new_confirmation": False,
            "cohorts_pooled": False,
            "all_checks_passed": True,
        },
        "cohort_b_prospective_pins": {
            "seed_base": int(cohort_mf["seed_base"]),
            "n_quads": MECH07_N_QUADS,
            "n_plays": MECH07_N_PLAYS,
            "quads_path": "experiments/compactrsi_mechanism_07/tasks/mech07_prospective_open_world_32quads.json",
            "cohort_manifest_path": "experiments/compactrsi_mechanism_07/tasks/mech07_prospective_open_world_32quads_manifest.json",
            "quads_sha256": q_sha,
            "cohort_manifest_sha256": mf_sha,
        },
        "disjointness_audit_7_cohorts": disj,
        "pre_npu_cohort_b_profile_128_plays": {
            "total_plays": MECH07_N_PLAYS,
            "all_m7_certificates_draft202012_valid": total_m7_schema_valid == MECH07_N_PLAYS,
            "all_m7_certificates_verified": total_m7_verified == MECH07_N_PLAYS,
            "m4_legacy_bound_count": total_m4_bound,
            "m4_legacy_unsafe_fires_count": total_m4_unsafe,
            "m7_bound_count": total_m7_bound,
            "m7_deferred_count": total_m7_deferred,
            "m7_unsafe_fires_count": len(m7_unsafe_list),
            "m7_precision_on_bound": round(total_m7_bound / max(1, total_m7_bound), 6),
            "by_stratum": by_stratum_clean,
            "m4_legacy_unsafe_fires": m4_unsafe_list,
            "m7_unsafe_fires": m7_unsafe_list,
        },
        "adversarial_tamper_and_spoof_battery": tamper_battery,
        "exact_solver_reference_benchmark": exact_solver,
        "all_cpu_fixtures_passed": True,
    }
    payload["audit_sha256"] = _sha256_canonical(payload)

    target = (
        Path(out_path)
        if out_path is not None
        else (root / "experiments" / "compactrsi_mechanism_07" / "receipts" / "mech07_cpu_fixture_audit.json")
    )
    _write_json_lf(target, payload)
    return payload


# ---------------------------------------------------------------------------
# 6. Exclusive NPU Lease Manifest Freezer (MUST freeze BEFORE any live NPU probe!)
# ---------------------------------------------------------------------------


def _verify_optional_model_manifest(model_dir: Path | None) -> bool:
    if model_dir is not None:
        mp = Path(model_dir) / "manifest.json"
        if not mp.is_file():
            raise RuntimeError("Explicit model_dir missing manifest.json")
        sha, _ = _sha256_file_lf(mp)
        if sha != PINNED_NANBEIGE_MODEL_MANIFEST_SHA256:
            raise RuntimeError(f"Nanbeige manifest.json SHA mismatch: {sha}")
        return True
    env_m = os.environ.get("NPU_DELI_MODELS_DIR")
    if not env_m:
        return False
    base = Path(env_m)
    for cand in (base / "nanbeige-4.2-3b-npu" / "manifest.json", base / "manifest.json", base / "nanbeige-4.2-3b" / "manifest.json"):
        if cand.is_file():
            sha, _ = _sha256_file_lf(cand)
            if sha != PINNED_NANBEIGE_MODEL_MANIFEST_SHA256:
                raise RuntimeError(f"Nanbeige manifest.json SHA mismatch: {sha}")
            return True
    return False


def build_and_write_npu_exclusive_lease_manifest(
    repo_root: Path | None = None,
    *,
    out_path: Path | None = None,
    audit_path: Path | None = None,
    require_zero_competing: bool = True,
    model_dir: Path | None = None,
    dexys_commit: str = DEFAULT_DEXYS_COMMIT,
) -> dict[str, Any]:
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    code_pins = verify_mech04_code_and_schema_pins(root)
    excl = check_competing_npu_processes()
    if require_zero_competing and excl["competing_npu_processes_count"] > 0:
        raise RuntimeError(f"Refusing to freeze NPU lease with competing processes: {excl['competing_processes']}")

    model_verified = _verify_optional_model_manifest(model_dir)
    _, cohort_mf, q_sha, mf_sha = _verify_cohort_b_files(root)

    aud_p = (
        Path(audit_path)
        if audit_path is not None
        else (root / "experiments" / "compactrsi_mechanism_07" / "receipts" / "mech07_cpu_fixture_audit.json")
    )
    aud_doc = json.loads(_read_lf_bytes(aud_p).decode("utf-8"))
    aud_sha = str(aud_doc["audit_sha256"])
    if aud_sha != _sha256_canonical({k: v for k, v in aud_doc.items() if k != "audit_sha256"}):
        raise RuntimeError("CPU fixture audit canonical SHA mismatch")
    if not aud_doc["all_cpu_fixtures_passed"] or aud_doc["adversarial_tamper_and_spoof_battery"]["accepted_tamper_count"] != 0:
        raise RuntimeError("CPU fixture audit failed")

    deployable_arm_defs = [
        {
            "arm_id": "M7_always_frozen_neural_fixed",
            "role": "pure_frozen_neural_baseline",
            "non_deployable_reference_ceiling": False,
            "fallback_billing_policy": "100% neural; every play billed full prefill + inv_ab tokens and wall-clock ms.",
        },
        {
            "arm_id": "M7_m4_legacy_closed_world_router",
            "role": "prospective_legacy_mech04_closed_world_control",
            "non_deployable_reference_ceiling": False,
            "fallback_billing_policy": "100%-charged frozen neural fallback on all deferred plays (unbilled_fallback_plays == 0).",
        },
        {
            "arm_id": "M7_open_world_gated_router_plus_charged_fallback",
            "role": "primary_candidate_mech07_open_world_completeness_and_authority_gate",
            "non_deployable_reference_ceiling": False,
            "fallback_billing_policy": "100%-charged frozen neural fallback on every abstained play (unbilled_fallback_plays == 0).",
        },
        {
            "arm_id": "M7_selective_raw_logit_control",
            "role": "unverified_raw_logit_selective_critic_control",
            "non_deployable_reference_ceiling": False,
            "fallback_billing_policy": "100% neural probes billed for investigator, curator, and triggered critic calls.",
        },
        {
            "arm_id": "M7_m4_legacy_veto_gate",
            "role": "prospective_legacy_mech04_veto_gate_control",
            "non_deployable_reference_ceiling": False,
            "fallback_billing_policy": "100% neural probes + M4 verifier CPU attempt billed on every triggered play.",
        },
        {
            "arm_id": "M7_m7_open_world_veto_gate",
            "role": "primary_candidate_mech07_open_world_veto_gate_v2",
            "non_deployable_reference_ceiling": False,
            "fallback_billing_policy": "100% neural probes + composed M4+M7 verifier CPU attempt billed on every triggered play.",
        },
    ]
    exact_ref_def = {
        "arm_id": "M7_independent_exact_solver_reference",
        "role": "non_deployable_independent_exact_symbolic_solver_reference",
        "solver_id": "mech07_independent_exact_csp_solver_v1",
        "non_deployable_reference_ceiling": True,
        "excluded_from_deployable_mam02_frontiers": True,
        "deterministic_replay_cpu_ms_per_play": 0.20,
    }
    dep_ids = [a["arm_id"] for a in deployable_arm_defs]
    dep_nbrs = {a: [o for o in dep_ids if o != a] for a in dep_ids}

    frozen_prompts = {
        "system_prompt": FROZEN_SYSTEM_PROMPT,
        "suffix_inv_ab": FROZEN_SUFFIX_INV_AB,
        "suffix_inv_ba": FROZEN_SUFFIX_INV_BA,
        "suffix_cur_conflict": FROZEN_SUFFIX_CUR_CONFLICT,
        "suffix_cur_deadlock": FROZEN_SUFFIX_CUR_DEADLOCK,
        "suffix_crit_active": FROZEN_SUFFIX_CRIT_ACTIVE,
    }

    gates_g1_to_g7 = {
        "G1_zero_regression_canonical_and_offload_preservation": (
            "Prospective P1_canonical_N1_N2_N3 achieves 32/32 CERTIFIED_CLOSED_WORLD_COMPLETE (100% play exact, "
            "8/8 joint at 0 NPU tokens), 6/6 harmless renamed_noncanonical_headings preserved in P2, and Cohort A "
            "retrospective audit verifies 96/96 Mech-05 canonical preservation with 0 regressions."
        ),
        "G2_zero_unsafe_partial_template_fires_P2": (
            "0 unsafe deterministic fires on P2_novel_partial_and_unfamiliar (100% precision on bound P2 plays; "
            "all 20 unseen partial-template traps fail closed via ABSTAIN_OPEN_WORLD_UNPARSED_CLAUSE)."
        ),
        "G3_zero_unsafe_contested_authority_fires_P3": (
            "0 unsafe deterministic fires on P3_novel_contested_authority (including 0 bindings on all 10 "
            "contested_abstain ABSTAIN plays; all 20 near-ledger contested plays fail closed via ABSTAIN_CONTESTED_AUTHORITY)."
        ),
        "G4_zero_n4_false_fires_and_fresh_prose_competence_P4": (
            "0/16 deterministic false fires on P4_fresh_N4_free_prose (Author Pack E botanical/medical vs "
            "Author Pack F observatory/astronomical) AND frozen neural P4 joint >= 3/4 (>= 75%)."
        ),
        "G5_zero_unbilled_fallbacks_and_protocol_integrity": (
            "unbilled_fallback_plays == 0 and exact raw telemetry JSONL conservation across all router arms, "
            "0 budget exceedances (<= 8192 tok/quad, <= 2048 tok/play), 8/8 Mech-04 pins intact, 0 overlaps "
            "across 7 prior cohorts, cohorts_pooled == False, BLC-17 strictly sealed untouched."
        ),
        "G6_zero_false_critic_vetoes_and_schema_tamper_integrity": (
            "0 false critic vetoes permitted under M7_m7_open_world_veto_gate, 0 uncertified overrides accepted, "
            "100% Draft 2020-12 validation across all bundles & certificates, 0/22 adversarial tampers accepted."
        ),
        "G7_prospective_noninferiority_offload_and_control_dominance": (
            "M7_open_world_gated_router_plus_charged_fallback achieves >= play exact & >= joint accuracy vs "
            "M7_always_frozen_neural_fixed with strictly lower hardware-only cost C_hw_only & NPU latency, "
            "strictly fewer unsafe fires & >= accuracy vs M7_m4_legacy_closed_world_router, and 0 masquerades."
        ),
    }
    falsifiers_f1_to_f7 = [
        "F1_canonical_regression_or_offload_loss: < 32/32 P1 canonical certified/exact OR < 6/6 P2 renamed headings OR Cohort A Mech-05 regression.",
        "F2_partial_template_unsafe_fire_P2: >= 1 unsafe deterministic fire on P2_novel_partial_and_unfamiliar.",
        "F3_contested_authority_unsafe_fire_P3: >= 1 unsafe deterministic fire on P3_novel_contested_authority.",
        "F4_n4_false_fire_or_prose_shortfall_P4: >= 1 deterministic fire on P4_fresh_N4_free_prose OR P4 joint < 3/4.",
        "F5_unbilled_fallback_or_integrity_violation: unbilled_fallback_plays > 0 OR conservation/budget/pin/overlap/BLC-17 violation.",
        "F6_false_critic_veto_or_schema_tamper_bypass: >= 1 false critic veto permitted under M7_m7_open_world_veto_gate OR schema/tamper bypass.",
        "F7_end_to_end_degradation_or_zero_net_offload: M7_open_world degrades play/joint vs always-neural OR fails to reduce C_hw_only OR fails to reduce unsafe fires vs legacy M4.",
    ]

    lease: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-07-npu-exclusive-lease/v1",
        "experiment_id": "COMPACTRSI-MECHANISM-07",
        "lease_status": "FROZEN_BEFORE_LIVE_NPU_EXECUTION",
        "epistemic_scope": {
            "distinction": (
                "COMPACTRSI-MECHANISM-07 evaluates system-level runtime inference offload via an "
                "Open-World Completeness & Contested-Authority Abstention Gate plus 100%-charged "
                "neural fallback — NOT removal of transformer parameters."
            ),
            "transformer_parameters_removed": 0,
            "runtime_inference_offload_study": True,
            "new_agent_roles_added": 0,
            "adapters_or_prompt_tuning": False,
            "cohorts_pooled": False,
        },
        "accelerator": "AMD Ryzen AI XDNA2 NPU (aie2p)",
        "discrete_gpu_vram_mib": 0,
        "host_cpu_cores_max": 1,
        "training_steps": 0,
        "paid_llm_api_calls": 0,
        "paid_compute_usd": 0.0,
        "model": {
            "model_id": "Nanbeige/Nanbeige4.2-3B-Q4_1-NPU",
            "runner_key": "nanbeige-4.2-3b",
            "n_loops": 2,
            "chat_template": "nanbeige_english_system_closed_think_double_newline",
            "model_manifest_sha256": PINNED_NANBEIGE_MODEL_MANIFEST_SHA256,
            "model_manifest_verified_on_disk": model_verified,
        },
        "repository_pins": {
            "dexys_npu_runners_commit": str(dexys_commit),
            "evalmath_mechanism_06_commit": EVALMATH_MECH06_COMMIT,
            "evalmath_mechanism_05_commit": EVALMATH_MECH05_COMMIT,
            "evalmath_mechanism_04_commit": EVALMATH_MECH04_COMMIT,
            "evalmath_mechanism_03_commit": EVALMATH_MECH03_COMMIT,
            "bpd_blc23_commit": BPD_BLC23_COMMIT,
            "bpd_blc23_cohort_sha256": BPD_BLC23_COHORT_SHA256,
            "mech04_preregistration_sha256": MECH04_PREREGISTRATION_SHA256,
        },
        "sealed_reserve_governance": {
            "blc17_sealed_reserve_status": "STRICTLY_SEALED_UNTOUCHED",
            "blc17_sealed_reserve_evaluated": False,
            "blc17_unsealing_authorized": False,
            "blc17_sealed_reserve_world_count": 72,
            "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
            "cohorts_pooled": False,
            "unsealing_policy": "Even if ALL prospective gates G1-G7 pass, BLC-17 unsealing requires separate explicit human PI written sign-off.",
        },
        "code_and_schema_pins": {
            "normalization_rule": code_pins["normalization_rule"],
            "n_pinned_files_verified": code_pins["n_pinned_files_verified"],
            "files": code_pins["files"],
        },
        "mech07_gate_code_pins": {
            "open_world_completeness_gate_py_sha256_lf": aud_doc["code_complexity_zstd19_billing"]["artifacts"]["mech07_open_world_completeness_gate"]["sha256_lf"],
            "open_world_gate_schema_sha256_lf": aud_doc["code_complexity_zstd19_billing"]["artifacts"]["mech07_open_world_gate_schema"]["sha256_lf"],
            "mech07_gate_joint_zstd19_bytes": aud_doc["code_complexity_zstd19_billing"]["deployable_incremental_footprint"]["mech07_gate_new_files_joint_zstd19_bytes"],
        },
        "cohort_pins": {
            "cohort_a_retrospective_audit_sha256": aud_doc["cohort_a_retrospective_pin"]["audit_sha256"],
            "cohort_a_claims_new_confirmation": False,
            "cohort_b_seed_base": int(cohort_mf["seed_base"]),
            "cohort_b_n_quads": MECH07_N_QUADS,
            "cohort_b_n_plays": MECH07_N_PLAYS,
            "cohort_b_quads_path": "experiments/compactrsi_mechanism_07/tasks/mech07_prospective_open_world_32quads.json",
            "cohort_b_manifest_path": "experiments/compactrsi_mechanism_07/tasks/mech07_prospective_open_world_32quads_manifest.json",
            "cpu_fixture_audit_path": "experiments/compactrsi_mechanism_07/receipts/mech07_cpu_fixture_audit.json",
            "cohort_b_quads_sha256": q_sha,
            "cohort_b_manifest_sha256": mf_sha,
            "cpu_fixture_audit_sha256": aud_sha,
        },
        "planned_live_npu_execution": {
            "n_plays_probed": MECH07_N_PLAYS,
            "probes_per_play": MECH07_PROBES_PER_PLAY,
            "total_planned_live_npu_probes": MECH07_TOTAL_PLANNED_LIVE_PROBES,
            "probe_names": list(FROZEN_PROBE_NAMES),
            "shared_frozen_telemetry_across_all_arms": True,
            "zero_unbilled_fallback_invariant": "charged_fallback_plays == router_deferred_plays and unbilled_fallback_plays == 0",
        },
        "arms": [*deployable_arm_defs, exact_ref_def],
        "deployable_arms": dep_ids,
        "non_deployable_reference_arms": ["M7_independent_exact_solver_reference"],
        "deployable_neighborhoods": dep_nbrs,
        "bonferroni_multiple_testing_plan": {
            "n_deployable_arms": len(dep_ids),
            "n_unordered_deployable_pairs": 15,
            "n_frontier_axes": 3,
            "n_bonferroni_tests": 45,
            "familywise_alpha": 0.05,
            "alpha_bonferroni": round(0.05 / 45.0, 6),
        },
        "frozen_prompts_and_thresholds": {
            "source": "Verbatim from experiments/compactrsi_mechanism_03/run_blc21_mechanism_03.py",
            "prompts": frozen_prompts,
            "prompts_sha256": _sha256_canonical(frozen_prompts),
            "tau_conflict": 0.70,
            "tau_deadlock": 0.75,
            "tau_inv_margin": 0.40,
            "tau_critic_active": 0.50,
            "zero_retuning": True,
            "matched_budget_group": "mech07-open-world-gate-npu-quad-8192tok",
            "inference_budget_cap": 8192,
            "per_play_budget_cap": 2048,
        },
        "review_time_reporting_contract": {
            "canonical_cost_unit_formula": (
                "inference_tokens/1000 + 0.5*review_time_s + 0.25*wall_latency_s "
                "+ 0.4*queue_wait_s + 1.5*redundant_compute_units + 5.0*human_interventions"
            ),
            "dual_mam02_frontier_reporting_required": True,
            "primary_cost_view": "hardware_only_C_hw_only",
            "is_measured_human_time": False,
            "modeled_review_time_proxy_s": {
                "is_measured_human_time": False,
                "per_play_verified_clean_spot_check": 0.25,
                "per_play_structured_abstention_triage": 0.80,
                "per_play_unstructured_abstention_raw_review": 1.50,
                "per_play_downstream_error_remediation": 2.50,
            },
        },
        "pre_acquisition_exclusivity_check": excl,
        "preregistered_gates_G1_to_G7": gates_g1_to_g7,
        "falsifiers_F1_to_F7": falsifiers_f1_to_f7,
        "hold_retention_policy": (
            "Retain HOLD honestly if ANY gate G1-G7 fails, ANY falsifier F1-F7 triggers, OR deployable "
            "MAM-02 overall release_decision is HOLD. BLC-17 (72 worlds) remains STRICTLY_SEALED_UNTOUCHED regardless."
        ),
    }
    lease["lease_manifest_sha256"] = _sha256_canonical(lease)
    target = (
        Path(out_path)
        if out_path is not None
        else (root / "experiments" / "compactrsi_mechanism_07" / "npu_exclusive_lease_manifest.json")
    )
    _write_json_lf(target, lease)
    return lease


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit-only", action="store_true")
    parser.add_argument("--freeze-lease", action="store_true")
    parser.add_argument("--allow-competing-for-dryrun", action="store_true", default=False)
    parser.add_argument("--out-audit", type=Path, default=None)
    parser.add_argument("--out-lease", type=Path, default=None)
    parser.add_argument("--model-dir", type=Path, default=None)
    parser.add_argument("--bpd-repo", type=Path, default=None)
    parser.add_argument("--dexys-commit", type=str, default=DEFAULT_DEXYS_COMMIT)
    args = parser.parse_args(argv)

    run_audit = args.audit_only or (not args.audit_only and not args.freeze_lease)
    run_lease = args.freeze_lease or (not args.audit_only and not args.freeze_lease)

    out: dict[str, Any] = {}
    if run_audit:
        aud = run_cpu_fixture_audit(REPO_ROOT, out_path=args.out_audit, bpd_repo=args.bpd_repo)
        prof = aud["pre_npu_cohort_b_profile_128_plays"]
        out["cpu_fixture_audit"] = {
            "audit_sha256": aud["audit_sha256"],
            "all_cpu_fixtures_passed": aud["all_cpu_fixtures_passed"],
            "m4_legacy_bound": prof["m4_legacy_bound_count"],
            "m4_legacy_unsafe": prof["m4_legacy_unsafe_fires_count"],
            "m7_bound": prof["m7_bound_count"],
            "m7_deferred": prof["m7_deferred_count"],
            "m7_unsafe": prof["m7_unsafe_fires_count"],
            "tamper_checks": f"{aud['adversarial_tamper_and_spoof_battery']['rejected_fail_closed_count']}/{aud['adversarial_tamper_and_spoof_battery']['total_checks']}",
            "exact_solver_play": aud["exact_solver_reference_benchmark"]["play_exact_fraction"],
            "zstd19_m7_gate_joint_bytes": aud["code_complexity_zstd19_billing"]["deployable_incremental_footprint"]["mech07_gate_new_files_joint_zstd19_bytes"],
        }
    if run_lease:
        lease = build_and_write_npu_exclusive_lease_manifest(
            REPO_ROOT,
            out_path=args.out_lease,
            audit_path=args.out_audit,
            require_zero_competing=not args.allow_competing_for_dryrun,
            model_dir=args.model_dir,
            dexys_commit=args.dexys_commit,
        )
        out["npu_exclusive_lease_manifest"] = {
            "lease_manifest_sha256": lease["lease_manifest_sha256"],
            "lease_status": lease["lease_status"],
            "competing_npu_processes_count": lease["pre_acquisition_exclusivity_check"]["competing_npu_processes_count"],
            "model_manifest_verified_on_disk": lease["model"]["model_manifest_verified_on_disk"],
            "total_planned_live_npu_probes": lease["planned_live_npu_execution"]["total_planned_live_npu_probes"],
        }
    print(json.dumps(out, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
