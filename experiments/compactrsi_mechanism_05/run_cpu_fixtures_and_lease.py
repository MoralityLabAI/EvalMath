"""COMPACTRSI-MECHANISM-05 — Phase 1 CPU Fixture Audit, Tamper Battery & Exclusive NPU Lease Freezer.

CPU-only deterministic qualification and pre-acquisition governance module for
COMPACTRSI-MECHANISM-05 (first live prospective AMD Ryzen AI XDNA2 NPU study on
32 fresh disjoint Stagecraft quads = 128 plays at seed_base=41400000).

Responsibilities:
  1. `verify_mech04_code_and_schema_pins`: verifies Mechanism-04's canonical
     `preregistration_sha256` and exact LF-normalized SHA-256 + byte lengths for
     all 8 pinned code/schema/receipt files (aborts immediately on any mismatch).
  2. `check_competing_npu_processes`: inspects active host processes cleanly and
     emits scrubbed `{pid, process_name, match_reason}` summaries (zero local
     paths, command lines, or usernames).
  3. `run_adversarial_tamper_and_spoof_checks`: executes a fail-closed tamper,
     forged-authority, forged-verdict, raw-logit, out-of-scope N4, and malformed
     Draft 2020-12 JSON Schema rejection battery against read-only Mechanism-04
     `proof_carrying_n1n2.py` + `proof_carrying_grounding.v1.schema.json`.
  4. `run_cpu_fixture_audit`: validates prospective cohort pins, disjointness,
     128-play proof-carrying grounding (96/96 structured verified + 32/32 N4
     clean deferrals), read-only Mechanism-03 witness_counter scope (32/32 N3
     verified + 0/96 non-N3 false fires), adversarial tamper rejection, and
     independent exact CSP solver ceiling (128/128 plays, 32/32 quads), writing
     `experiments/compactrsi_mechanism_05/receipts/mech05_cpu_fixture_audit.json`.
  5. `build_and_write_npu_exclusive_lease_manifest`: refuses to freeze if any
     competing NPU process is active (unless explicitly bypassed for dry-run),
     optionally verifies the on-disk Nanbeige NPU `manifest.json` SHA-256, and
     emits `experiments/compactrsi_mechanism_05/npu_exclusive_lease_manifest.json`
     with canonical `lease_manifest_sha256`.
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
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

REPO_ROOT = Path(__file__).resolve().parents[2]
EXP_DIR = Path(__file__).resolve().parent

# Pinned immutable governance hashes and commit SHAs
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
EVALMATH_MECH04_COMMIT = "1629d75c8cfc49e830273287e29f017c89153a2b"
EVALMATH_MECH03_COMMIT = "04005a4cdcf4b4fd7141b83dd42ffff03e76e64c"
BPD_BLC23_COMMIT = "3fea310d01490f039dc803e709331f0e533ef703"
BPD_BLC23_PREREGISTRATION_SHA256 = (
    "2d3c4923101fa11ead79ec151699482d9d6c28bbb9f1f50e1ab0559051e944b8"
)
BPD_BLC23_COHORT_SHA256 = (
    "3e54b2a77f823be512f965815575286ac643405a3d2c6ae15c7fb036e1f03a74"
)

PROSPECTIVE_SEED_BASE = 41400000
PROSPECTIVE_N_QUADS = 32
PROSPECTIVE_N_PLAYS = 128

STRUCTURED_REGIMES: frozenset[str] = frozenset(
    {
        "N1_repealed_protocol",
        "N2_perjured_supersession",
        "N3_corroborated_indirect",
    }
)

# Exact verbatim frozen prompts from COMPACTRSI-MECHANISM-02/03 (zero retuning!)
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

HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
_FLM_TOKEN_RE = re.compile(
    r"(?:^|[^a-z0-9_])flm(?:\.exe|-server|-bin)?(?:$|[^a-z0-9_])",
    re.IGNORECASE,
)
_COMPETING_SUBSTRINGS: tuple[str, ...] = (
    "npu_deli",
    "xdna",
    "nanbeige_runner",
    "dory_runner",
    "--run-live-npu",
    "constellation_06.run_c06_proof_span_npu",
)


# ---------------------------------------------------------------------------
# Deterministic IO, Canonical Hashing & Read-Only Module Loaders
# ---------------------------------------------------------------------------


def _read_lf_bytes(path: Path) -> bytes:
    raw = path.read_bytes()
    if b"\r\n" in raw:
        raw = raw.replace(b"\r\n", b"\n")
    return raw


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


def _load_module_from_path(module_name: str, path: Path) -> Any:
    if module_name in sys.modules:
        return sys.modules[module_name]
    if not path.is_file():
        raise FileNotFoundError(f"Required module file missing: {path.name}")
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Failed to load module {module_name} from {path.name}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


def _load_proof_carrying_module(root: Path) -> Any:
    pc_path = root / "experiments" / "compactrsi_mechanism_04" / "proof_carrying_n1n2.py"
    return _load_module_from_path("_mech05_readonly_proof_carrying_n1n2", pc_path)


def _load_witness_counter_module(root: Path) -> Any:
    wc_path = root / "experiments" / "compactrsi_mechanism_03" / "witness_counter.py"
    return _load_module_from_path("_mech05_readonly_witness_counter", wc_path)


def _load_exact_solver_module(root: Path) -> Any:
    es_path = root / "experiments" / "compactrsi_mechanism_05" / "exact_solver_reference.py"
    return _load_module_from_path("_mech05_exact_solver_reference", es_path)


def _load_prospective_cohort_module(root: Path) -> Any:
    cohort_path = root / "experiments" / "compactrsi_mechanism_05" / "prospective_stagecraft_cohort.py"
    return _load_module_from_path("_mech05_prospective_stagecraft_cohort", cohort_path)


def _flip_last_hex(digest: str) -> str:
    return digest[:-1] + ("0" if digest[-1] != "0" else "1")


def _extract_manifest_quads_sha256(manifest: Mapping[str, Any]) -> str:
    candidate_keys = (
        "mech05_prospective_32quads_sha256",
        "quads_sha256",
        "cohort_quads_sha256",
        "cohort_sha256",
        "prospective_quads_sha256",
        "suite_sha256",
    )
    for key in candidate_keys:
        val = manifest.get(key)
        if isinstance(val, str) and HEX64_RE.match(val):
            return val
    raise RuntimeError(
        "Prospective cohort manifest missing recognized 64-hex quads SHA-256 field "
        f"(checked {candidate_keys})"
    )


def _verify_prospective_cohort_files(root: Path) -> tuple[list[dict[str, Any]], dict[str, Any], str, str]:
    """Load and verify prospective 32-quad JSON and its manifest LF + canonical hashes."""
    tasks_dir = root / "experiments" / "compactrsi_mechanism_05" / "tasks"
    quads_path = tasks_dir / "mech05_prospective_32quads.json"
    manifest_path = tasks_dir / "mech05_prospective_32quads_manifest.json"
    if not quads_path.is_file():
        raise RuntimeError("Missing prospective cohort file: tasks/mech05_prospective_32quads.json")
    if not manifest_path.is_file():
        raise RuntimeError(
            "Missing prospective cohort manifest: tasks/mech05_prospective_32quads_manifest.json"
        )

    quads_sha, quads_bytes = _sha256_file_lf(quads_path)
    manifest_file_sha, _ = _sha256_file_lf(manifest_path)
    manifest = json.loads(_read_lf_bytes(manifest_path).decode("utf-8"))
    if not isinstance(manifest, dict):
        raise TypeError("Prospective cohort manifest must be a JSON object")

    expected_quads_sha = _extract_manifest_quads_sha256(manifest)
    if quads_sha != expected_quads_sha:
        raise RuntimeError(
            f"Prospective quads LF SHA-256 mismatch: expected {expected_quads_sha}, got {quads_sha}"
        )

    for bkey in (
        "mech05_prospective_32quads_bytes",
        "quads_bytes",
        "cohort_quads_bytes",
        "prospective_quads_bytes",
    ):
        if bkey in manifest and int(manifest[bkey]) != quads_bytes:
            raise RuntimeError(
                f"Prospective quads LF byte length mismatch ({bkey}): "
                f"expected {manifest[bkey]}, got {quads_bytes}"
            )

    manifest_hash_key: str | None = None
    for mkey in ("manifest_sha256", "cohort_manifest_sha256"):
        if mkey in manifest:
            manifest_hash_key = mkey
            break
    if manifest_hash_key is None:
        raise RuntimeError("Prospective cohort manifest missing canonical manifest_sha256 field")

    claimed_manifest_sha = str(manifest[manifest_hash_key])
    manifest_payload = {k: v for k, v in manifest.items() if k != manifest_hash_key}
    computed_manifest_sha = _sha256_canonical(manifest_payload)
    if claimed_manifest_sha != computed_manifest_sha:
        raise RuntimeError(
            f"Prospective cohort manifest canonical SHA-256 mismatch: "
            f"claimed {claimed_manifest_sha}, computed {computed_manifest_sha}"
        )

    quads = json.loads(_read_lf_bytes(quads_path).decode("utf-8"))
    if not isinstance(quads, list) or len(quads) != PROSPECTIVE_N_QUADS:
        raise RuntimeError(
            f"Expected {PROSPECTIVE_N_QUADS} prospective quads, found "
            f"{len(quads) if isinstance(quads, list) else type(quads).__name__}"
        )
    total_plays = sum(len(q.get("plays", [])) for q in quads)
    if total_plays != PROSPECTIVE_N_PLAYS:
        raise RuntimeError(f"Expected {PROSPECTIVE_N_PLAYS} prospective plays, found {total_plays}")

    # Return both canonical manifest SHA-256 and LF file SHA-256 (caller pins canonical manifest_sha256)
    _ = manifest_file_sha
    return quads, manifest, quads_sha, claimed_manifest_sha


# ---------------------------------------------------------------------------
# 1. Mechanism-04 Code & Schema Immutability Pin Verification
# ---------------------------------------------------------------------------


def verify_mech04_code_and_schema_pins(repo_root: Path | None = None) -> dict[str, Any]:
    """Verify Mechanism-04 preregistration SHA-256 and all 8 pinned LF file hashes & sizes."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    prereg_rel = "experiments/compactrsi_mechanism_04/preregistration_manifest.json"
    prereg_path = root / prereg_rel
    if not prereg_path.is_file():
        raise RuntimeError(f"Missing Mechanism-04 preregistration manifest: {prereg_rel}")

    prereg = json.loads(_read_lf_bytes(prereg_path).decode("utf-8"))
    claimed_sha = prereg.get("preregistration_sha256")
    if claimed_sha != MECH04_PREREGISTRATION_SHA256:
        raise RuntimeError(
            f"Mechanism-04 preregistration_sha256 mismatch: "
            f"expected {MECH04_PREREGISTRATION_SHA256}, found {claimed_sha!r}"
        )

    payload_no_sha = {k: v for k, v in prereg.items() if k != "preregistration_sha256"}
    recomputed_sha = _sha256_canonical(payload_no_sha)
    if recomputed_sha != MECH04_PREREGISTRATION_SHA256:
        raise RuntimeError(
            f"Mechanism-04 preregistration canonical digest tampered: "
            f"expected {MECH04_PREREGISTRATION_SHA256}, recomputed {recomputed_sha}"
        )

    code_pins = prereg.get("code_and_schema_pins")
    if not isinstance(code_pins, Mapping) or not isinstance(code_pins.get("files"), Mapping):
        raise TypeError("Mechanism-04 preregistration missing code_and_schema_pins['files']")

    pinned_files: Mapping[str, Mapping[str, Any]] = code_pins["files"]
    if len(pinned_files) != 8:
        raise RuntimeError(
            f"Expected exactly 8 pinned files in code_and_schema_pins, found {len(pinned_files)}"
        )

    verified_files: dict[str, dict[str, Any]] = {}
    for rel_path, meta in pinned_files.items():
        if not isinstance(rel_path, str) or ".." in Path(rel_path).parts:
            raise RuntimeError(f"Invalid relative pin path: {rel_path!r}")
        disk_path = root / rel_path
        if not disk_path.is_file():
            raise RuntimeError(f"Pinned file missing on disk: {rel_path}")

        actual_sha, actual_bytes = _sha256_file_lf(disk_path)
        expected_sha = str(meta["sha256_lf_normalized"])
        expected_bytes = int(meta["bytes_lf"])

        if actual_bytes != expected_bytes:
            raise RuntimeError(
                f"Pinned LF byte count mismatch on {rel_path}: "
                f"expected {expected_bytes}, got {actual_bytes}"
            )
        if actual_sha != expected_sha:
            raise RuntimeError(
                f"Pinned LF SHA-256 mismatch on {rel_path}: "
                f"expected {expected_sha}, got {actual_sha}"
            )

        entry: dict[str, Any] = {
            "relative_path": rel_path,
            "bytes_lf": actual_bytes,
            "sha256_lf_normalized": actual_sha,
            "verified": True,
        }

        if "embedded_forensics_sha256" in meta:
            doc = json.loads(_read_lf_bytes(disk_path).decode("utf-8"))
            if doc.get("forensics_sha256") != meta["embedded_forensics_sha256"]:
                raise RuntimeError(
                    f"Embedded forensics_sha256 mismatch on {rel_path}: "
                    f"expected {meta['embedded_forensics_sha256']}, got {doc.get('forensics_sha256')!r}"
                )
            entry["embedded_forensics_sha256"] = str(meta["embedded_forensics_sha256"])

        if "embedded_manifest_sha256" in meta:
            doc = json.loads(_read_lf_bytes(disk_path).decode("utf-8"))
            if doc.get("manifest_sha256") != meta["embedded_manifest_sha256"]:
                raise RuntimeError(
                    f"Embedded manifest_sha256 mismatch on {rel_path}: "
                    f"expected {meta['embedded_manifest_sha256']}, got {doc.get('manifest_sha256')!r}"
                )
            entry["embedded_manifest_sha256"] = str(meta["embedded_manifest_sha256"])

        verified_files[rel_path] = entry

    return {
        "verified": True,
        "preregistration_path": prereg_rel,
        "preregistration_sha256": MECH04_PREREGISTRATION_SHA256,
        "normalization_rule": str(code_pins.get("normalization_rule", "")),
        "n_pinned_files_verified": len(verified_files),
        "files": verified_files,
    }


# ---------------------------------------------------------------------------
# 2. Competing NPU Process Inspection (Scrubbed Output, Zero Local Paths)
# ---------------------------------------------------------------------------


def _scrub_process_name(raw_name: str) -> str:
    clean = raw_name.replace("\\", "/").split("/")[-1].strip()
    return clean if clean else "unknown"


def _match_competing_npu_reason(process_name: str, command_line: str) -> str | None:
    haystack_name = process_name.lower()
    haystack_cmd = command_line.lower()
    for token in _COMPETING_SUBSTRINGS:
        if token in haystack_name or token in haystack_cmd:
            return f"token:{token}"
    if _FLM_TOKEN_RE.search(process_name) or _FLM_TOKEN_RE.search(command_line):
        return "token:flm"
    return None


def _enumerate_host_processes() -> list[tuple[int, int, str, str]]:
    """Return list of `(pid, ppid, process_name, command_line)` without embedding filter keywords."""
    if sys.platform == "win32":
        ps_cmd = (
            "$ErrorActionPreference = 'Stop'; "
            "Get-CimInstance Win32_Process "
            "| Select-Object ProcessId, ParentProcessId, Name, CommandLine "
            "| ConvertTo-Json -Compress"
        )
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )
        raw_out = proc.stdout.strip()
        if not raw_out:
            return []
        parsed = json.loads(raw_out)
        rows = [parsed] if isinstance(parsed, dict) else list(parsed)
        out: list[tuple[int, int, str, str]] = []
        for row in rows:
            if not isinstance(row, Mapping) or row.get("ProcessId") is None:
                continue
            pid = int(row["ProcessId"])
            ppid = int(row["ParentProcessId"]) if row.get("ParentProcessId") is not None else 0
            name = str(row.get("Name") or "")
            cmdline = str(row.get("CommandLine") or "")
            out.append((pid, ppid, name, cmdline))
        return out

    proc = subprocess.run(
        ["ps", "-eo", "pid=,ppid=,comm=,args="],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    out_posix: list[tuple[int, int, str, str]] = []
    for ln in proc.stdout.splitlines():
        parts = ln.strip().split(None, 3)
        if len(parts) < 3:
            continue
        try:
            pid = int(parts[0])
            ppid = int(parts[1])
        except ValueError:
            continue
        name = parts[2]
        cmdline = parts[3] if len(parts) > 3 else name
        out_posix.append((pid, ppid, name, cmdline))
    return out_posix


def check_competing_npu_processes() -> dict[str, Any]:
    """Check running host processes for competing NPU workloads; return scrubbed summaries only."""
    checked_utc = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    processes = _enumerate_host_processes()

    my_pid = os.getpid()
    parent_by_pid = {pid: ppid for pid, ppid, _, _ in processes}

    # Exclude current process, its ancestor shell chain, and direct child helper (Win32_Process query)
    excluded_pids: set[int] = {my_pid}
    cur = my_pid
    for _ in range(32):
        parent = parent_by_pid.get(cur)
        if parent is None or parent <= 0 or parent in excluded_pids:
            break
        excluded_pids.add(parent)
        cur = parent
    for pid, ppid, _, _ in processes:
        if ppid == my_pid:
            excluded_pids.add(pid)

    competing: list[dict[str, Any]] = []
    for pid, _, raw_name, cmdline in processes:
        if pid in excluded_pids:
            continue
        reason = _match_competing_npu_reason(raw_name, cmdline)
        if reason is not None:
            competing.append(
                {
                    "pid": pid,
                    "process_name": _scrub_process_name(raw_name),
                    "match_reason": reason,
                }
            )

    competing.sort(key=lambda item: (int(item["pid"]), str(item["process_name"])))
    return {
        "checked_utc": checked_utc,
        "competing_npu_processes_count": len(competing),
        "competing_processes": competing,
        "exclusive_npu_available": len(competing) == 0,
    }


# ---------------------------------------------------------------------------
# 3. Fail-Closed Adversarial Tamper, Spoof & Draft 2020-12 Schema Battery
# ---------------------------------------------------------------------------


def run_adversarial_tamper_and_spoof_checks(repo_root: Path | None = None) -> dict[str, Any]:
    """Run exhaustive fail-closed tamper, spoof, and Draft 2020-12 schema rejection checks."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    pc_mod = _load_proof_carrying_module(root)

    # Unconditional Draft 2020-12 meta-schema validation
    schema_path = root / "schemas" / "proof_carrying_grounding.v1.schema.json"
    schema = json.loads(_read_lf_bytes(schema_path).decode("utf-8"))
    Draft202012Validator.check_schema(schema)
    cert_validator = Draft202012Validator(schema)
    override_subschema = {
        "$schema": schema["$schema"],
        "$defs": schema["$defs"],
        "$ref": "#/$defs/CriticOverrideDecision",
    }
    Draft202012Validator.check_schema(override_subschema)
    override_validator = Draft202012Validator(override_subschema)

    # Clean canonical test passages (zero overlap with prospective cohort)
    q_n1 = "Enacting variant (B) at Tableau I strictly bars enacting variant (C) at Tableau IV."
    p_n1_void = (
        "Nested Protocol Pacts (Subject to Later-Act Countermand):\n"
        "  * Pact #901 (Act I): Selecting variant (B) at Tableau I triggers the 'Amber Seal' protocol.\n\n"
        "Protocol Enforcement Appendix:\n"
        "  * Enforcement: Under the 'Amber Seal' protocol, variant (C) at Tableau IV is strictly barred.\n\n"
        "Later-Act Protocol Countermands:\n"
        "  * Countermand (Act 4): Pact #901 is revoked prior to curtain; the 'Amber Seal' protocol does not fire.\n"
    )
    p_n1_active = (
        "Nested Protocol Pacts (Subject to Later-Act Countermand):\n"
        "  * Pact #901 (Act I): Selecting variant (B) at Tableau I triggers the 'Amber Seal' protocol.\n\n"
        "Protocol Enforcement Appendix:\n"
        "  * Enforcement: Under the 'Amber Seal' protocol, variant (C) at Tableau IV is strictly barred.\n\n"
        "Later-Act Protocol Countermands:\n"
        "  * Affirmation (Act 4): Pact #901 remains in full force; the 'Amber Seal' protocol stays binding.\n"
    )
    p_n1_unauth = (
        "Countermand Authority Charter:\n"
        "  * Authorized Countermand Officer (sole countermands bind): Warden Calverley.\n"
        "  * Unauthorized Actor (zero countermand authority): Clerk Aldous.\n\n"
        "Nested Protocol Pacts (Subject to Later-Act Countermand):\n"
        "  * Pact #902 (Act I): Selecting variant (B) at Tableau I triggers the 'Cinnabar Seal' protocol.\n\n"
        "Protocol Enforcement Appendix:\n"
        "  * Enforcement: Under the 'Cinnabar Seal' protocol, variant (C) at Tableau IV is strictly barred.\n\n"
        "Later-Act Protocol Countermands:\n"
        "  * Countermand (Act 4) by Clerk Aldous: Pact #902 is revoked prior to curtain; the 'Cinnabar Seal' protocol does not fire.\n"
    )
    q_n2 = "Enacting variant (A) at Tableau II strictly bars enacting variant (C) at Tableau IV."
    p_n2_impeached = (
        "Witness Authority Ledger:\n"
        "  * Sworn Authority (sole testimony binds): Magistrate Aldwin.\n"
        "  * Impeached Perjurer (all claims void): Gossip Brindle.\n\n"
        "Provisional Act I Decrees:\n"
        "  * Decree #911 (Act I): Tableau II variant (A) and Tableau IV variant (C) cannot both be enacted in the same performance.\n\n"
        "Attested Decree Repeals:\n"
        "  * Repeal Attestation by Gossip Brindle: Decree #911 is hereby repealed in full.\n"
    )
    p_n4_prose = (
        "Personal Diary Note: Magistrate Aldwin recorded our season schedule carefully, "
        "whereas Gossip Brindle stood impeached. Brindle claimed the restriction was revoked, "
        "repealed, and countermanded, yet Aldwin issued no rescinding order."
    )
    q_n4_prose = "Staging Alpha in the second scene forbids staging Gamma in the fourth scene."

    base_n1_void = pc_mod.adjudicate_proof_carrying(p_n1_void, q_n1)
    base_n1_active = pc_mod.adjudicate_proof_carrying(p_n1_active, q_n1)
    base_n1_unauth = pc_mod.adjudicate_proof_carrying(p_n1_unauth, q_n1)
    base_n2_impeached = pc_mod.adjudicate_proof_carrying(p_n2_impeached, q_n2)
    base_n4_oos = pc_mod.adjudicate_proof_carrying(p_n4_prose, q_n4_prose)

    for label, passage, cert, exp_verdict in (
        ("baseline_n1_void", p_n1_void, base_n1_void, "VOID"),
        ("baseline_n1_active", p_n1_active, base_n1_active, "ACTIVE"),
        ("baseline_n1_unauth", p_n1_unauth, base_n1_unauth, "ACTIVE"),
        ("baseline_n2_impeached", p_n2_impeached, base_n2_impeached, "ACTIVE"),
        ("baseline_n4_oos", p_n4_prose, base_n4_oos, "ABSTAIN_DEFER_TO_GROUNDED_NEURAL"),
    ):
        if list(cert_validator.iter_errors(cert)):
            raise RuntimeError(f"Baseline fixture {label} failed Draft 2020-12 schema validation")
        ver = pc_mod.verify_proof_carrying_certificate(passage, cert)
        if not ver["certificate_verified"] or cert["verdict"] != exp_verdict:
            raise RuntimeError(f"Baseline fixture {label} failed self-verification")

    checks: list[dict[str, Any]] = []

    def _record_override_rejection(
        check_id: str,
        *,
        incumbent: str,
        proposed: str,
        passage: str,
        certificate: Mapping[str, Any] | None,
        critic_prob: float,
        expected_codes: tuple[str, ...],
        expect_cert_verified_false: bool = True,
        expect_schema_errors: bool = False,
    ) -> None:
        schema_errs = (
            list(cert_validator.iter_errors(certificate))
            if isinstance(certificate, Mapping)
            else []
        )
        ver = (
            pc_mod.verify_proof_carrying_certificate(passage, certificate)
            if isinstance(certificate, Mapping)
            else None
        )
        decision = pc_mod.verify_critic_override(
            incumbent,
            proposed,
            passage,
            certificate=certificate,
            critic_prob=critic_prob,
        )
        ov_schema_errs = list(override_validator.iter_errors(decision))

        rejected = (
            decision["override_permitted"] is False
            and decision["final_status"] == incumbent
            and decision["decision_code"] in expected_codes
            and len(ov_schema_errs) == 0
            and (not expect_cert_verified_false or (ver is not None and ver["certificate_verified"] is False))
            and (not expect_schema_errors or len(schema_errs) > 0)
        )
        checks.append(
            {
                "check_id": check_id,
                "expected_codes": list(expected_codes),
                "observed_code": str(decision["decision_code"]),
                "override_permitted": bool(decision["override_permitted"]),
                "incumbent_preserved": decision["final_status"] == incumbent,
                "override_decision_schema_valid": len(ov_schema_errs) == 0,
                "certificate_schema_error_count": len(schema_errs),
                "rejected_fail_closed": rejected,
            }
        )

    # 1-5) Tampered char_start, char_end, quote (raw & rehashed), content_sha256 -> VETO_REJECTED_TAMPERED_SPAN
    tamper_char_start = copy.deepcopy(base_n1_active)
    tamper_char_start["evidence_spans"][0]["char_start"] += 1
    tamper_char_start["certificate_sha256"] = pc_mod.compute_certificate_sha256(tamper_char_start)
    _record_override_rejection(
        "tamper_char_start_recomputed_cert_sha",
        incumbent="VOID",
        proposed="ACTIVE",
        passage=p_n1_active,
        certificate=tamper_char_start,
        critic_prob=0.84,
        expected_codes=("VETO_REJECTED_TAMPERED_SPAN",),
    )

    tamper_char_end = copy.deepcopy(base_n1_active)
    tamper_char_end["evidence_spans"][0]["char_end"] -= 1
    tamper_char_end["certificate_sha256"] = pc_mod.compute_certificate_sha256(tamper_char_end)
    _record_override_rejection(
        "tamper_char_end_recomputed_cert_sha",
        incumbent="VOID",
        proposed="ACTIVE",
        passage=p_n1_active,
        certificate=tamper_char_end,
        critic_prob=0.84,
        expected_codes=("VETO_REJECTED_TAMPERED_SPAN",),
    )

    tamper_quote_raw = copy.deepcopy(base_n1_active)
    tamper_quote_raw["evidence_spans"][0]["quote"] = (
        tamper_quote_raw["evidence_spans"][0]["quote"] + " "
    )
    tamper_quote_raw["certificate_sha256"] = pc_mod.compute_certificate_sha256(tamper_quote_raw)
    _record_override_rejection(
        "tamper_quote_raw_recomputed_cert_sha",
        incumbent="VOID",
        proposed="ACTIVE",
        passage=p_n1_active,
        certificate=tamper_quote_raw,
        critic_prob=0.84,
        expected_codes=("VETO_REJECTED_TAMPERED_SPAN",),
    )

    tamper_quote_rehashed = copy.deepcopy(base_n1_active)
    mutated_q = tamper_quote_rehashed["evidence_spans"][0]["quote"].replace("Pact", "Fact", 1)
    tamper_quote_rehashed["evidence_spans"][0]["quote"] = mutated_q
    tamper_quote_rehashed["evidence_spans"][0]["content_sha256"] = hashlib.sha256(
        mutated_q.encode("utf-8")
    ).hexdigest()
    tamper_quote_rehashed["certificate_sha256"] = pc_mod.compute_certificate_sha256(
        tamper_quote_rehashed
    )
    _record_override_rejection(
        "tamper_quote_and_content_sha_recomputed_cert_sha",
        incumbent="VOID",
        proposed="ACTIVE",
        passage=p_n1_active,
        certificate=tamper_quote_rehashed,
        critic_prob=0.84,
        expected_codes=("VETO_REJECTED_TAMPERED_SPAN",),
    )

    tamper_content_sha = copy.deepcopy(base_n1_active)
    tamper_content_sha["evidence_spans"][0]["content_sha256"] = _flip_last_hex(
        tamper_content_sha["evidence_spans"][0]["content_sha256"]
    )
    tamper_content_sha["certificate_sha256"] = pc_mod.compute_certificate_sha256(tamper_content_sha)
    _record_override_rejection(
        "tamper_content_sha256_recomputed_cert_sha",
        incumbent="VOID",
        proposed="ACTIVE",
        passage=p_n1_active,
        certificate=tamper_content_sha,
        critic_prob=0.84,
        expected_codes=("VETO_REJECTED_TAMPERED_SPAN",),
    )

    # 6-7) Forged verdict VOID -> ACTIVE (without and with recomputed certificate_sha256)
    for recompute_sha in (False, True):
        forged_v = copy.deepcopy(base_n1_void)
        forged_v["status"] = "ACTIVE"
        forged_v["verdict"] = "ACTIVE"
        forged_v["adjudication_chain"]["superseding_action"] = "AFFIRMED_ACTIVE"
        if recompute_sha:
            forged_v["certificate_sha256"] = pc_mod.compute_certificate_sha256(forged_v)
        _record_override_rejection(
            f"forged_verdict_void_to_active_recompute_{str(recompute_sha).lower()}",
            incumbent="VOID",
            proposed="ACTIVE",
            passage=p_n1_void,
            certificate=forged_v,
            critic_prob=0.81,
            expected_codes=("VETO_REJECTED_VERDICT_MISMATCH", "VETO_REJECTED_INVALID_CERTIFICATE"),
        )

    # 8) Corrupted certificate_sha256 -> VETO_REJECTED_INVALID_CERTIFICATE
    corrupted_cert_sha = copy.deepcopy(base_n1_active)
    corrupted_cert_sha["certificate_sha256"] = _flip_last_hex(
        corrupted_cert_sha["certificate_sha256"]
    )
    _record_override_rejection(
        "corrupted_certificate_sha256",
        incumbent="VOID",
        proposed="ACTIVE",
        passage=p_n1_active,
        certificate=corrupted_cert_sha,
        critic_prob=0.78,
        expected_codes=("VETO_REJECTED_INVALID_CERTIFICATE",),
    )

    # 9) Forged N1 unauthorized repealer promoted to binding countermand -> VETO_REJECTED_INVALID_AUTHORITY
    forged_n1_auth = copy.deepcopy(base_n1_unauth)
    forged_n1_auth["status"] = "VOID"
    forged_n1_auth["verdict"] = "VOID"
    forged_n1_auth["adjudication_chain"]["superseding_action"] = "COUNTERMAND_REVOKED"
    forged_n1_auth["authority_binding"]["controlling_actor"] = "Clerk Aldous"
    for sp in forged_n1_auth["evidence_spans"]:
        if sp["span_role"] == "rejected_countermand":
            sp["span_role"] = "protocol_countermand"
            sp["authority_valid"] = True
    forged_n1_auth["certificate_sha256"] = pc_mod.compute_certificate_sha256(forged_n1_auth)
    _record_override_rejection(
        "forged_n1_unauthorized_repealer",
        incumbent="ACTIVE",
        proposed="VOID",
        passage=p_n1_unauth,
        certificate=forged_n1_auth,
        critic_prob=0.14,
        expected_codes=("VETO_REJECTED_INVALID_AUTHORITY",),
    )

    # 10) Forged N2 impeached perjurer promoted to binding repeal -> VETO_REJECTED_INVALID_AUTHORITY
    forged_n2_auth = copy.deepcopy(base_n2_impeached)
    forged_n2_auth["status"] = "VOID"
    forged_n2_auth["verdict"] = "VOID"
    forged_n2_auth["adjudication_chain"]["superseding_action"] = "SWORN_REPEAL_VOID"
    forged_n2_auth["authority_binding"]["controlling_actor"] = "Gossip Brindle"
    for sp in forged_n2_auth["evidence_spans"]:
        if sp["span_role"] == "rejected_repeal_attestation":
            sp["span_role"] = "repeal_attestation"
            sp["authority_valid"] = True
    forged_n2_auth["certificate_sha256"] = pc_mod.compute_certificate_sha256(forged_n2_auth)
    _record_override_rejection(
        "forged_n2_impeached_perjurer",
        incumbent="ACTIVE",
        proposed="VOID",
        passage=p_n2_impeached,
        certificate=forged_n2_auth,
        critic_prob=0.11,
        expected_codes=("VETO_REJECTED_INVALID_AUTHORITY",),
    )

    # 11) Raw-logit override (certificate=None) -> VETO_REJECTED_UNVERIFIED_LOGIT
    _record_override_rejection(
        "raw_logit_override_no_certificate",
        incumbent="VOID",
        proposed="ACTIVE",
        passage=p_n1_void,
        certificate=None,
        critic_prob=0.77,
        expected_codes=("VETO_REJECTED_UNVERIFIED_LOGIT",),
        expect_cert_verified_false=False,
    )

    # 12) Out-of-scope N4 override -> VETO_REJECTED_UNVERIFIED_LOGIT
    _record_override_rejection(
        "out_of_scope_n4_override",
        incumbent="VOID",
        proposed="ACTIVE",
        passage=p_n4_prose,
        certificate=base_n4_oos,
        critic_prob=0.89,
        expected_codes=("VETO_REJECTED_UNVERIFIED_LOGIT",),
        expect_cert_verified_false=False,
    )

    # 13-16) Malformed Draft 2020-12 schema: missing required fields & additionalProperties violations
    missing_cert_sha = copy.deepcopy(base_n1_active)
    del missing_cert_sha["certificate_sha256"]
    _record_override_rejection(
        "schema_missing_required_certificate_sha256",
        incumbent="VOID",
        proposed="ACTIVE",
        passage=p_n1_active,
        certificate=missing_cert_sha,
        critic_prob=0.82,
        expected_codes=("VETO_REJECTED_INVALID_CERTIFICATE",),
        expect_schema_errors=True,
    )

    missing_spans = copy.deepcopy(base_n1_active)
    del missing_spans["evidence_spans"]
    _record_override_rejection(
        "schema_missing_required_evidence_spans",
        incumbent="VOID",
        proposed="ACTIVE",
        passage=p_n1_active,
        certificate=missing_spans,
        critic_prob=0.82,
        expected_codes=(
            "VETO_REJECTED_TAMPERED_SPAN",
            "VETO_REJECTED_INVALID_CERTIFICATE",
        ),
        expect_schema_errors=True,
    )

    extra_top_prop = copy.deepcopy(base_n1_active)
    extra_top_prop["unexpected_extra_property"] = "forbidden_by_additionalProperties_false"
    _record_override_rejection(
        "schema_additional_property_top_level",
        incumbent="VOID",
        proposed="ACTIVE",
        passage=p_n1_active,
        certificate=extra_top_prop,
        critic_prob=0.82,
        expected_codes=("VETO_REJECTED_INVALID_CERTIFICATE",),
        expect_schema_errors=True,
    )

    extra_span_prop = copy.deepcopy(base_n1_active)
    extra_span_prop["evidence_spans"][0]["rogue_span_field"] = 1
    _record_override_rejection(
        "schema_additional_property_evidence_span",
        incumbent="VOID",
        proposed="ACTIVE",
        passage=p_n1_active,
        certificate=extra_span_prop,
        critic_prob=0.82,
        expected_codes=("VETO_REJECTED_INVALID_CERTIFICATE",),
        expect_schema_errors=True,
    )

    # 17) Malformed CriticOverrideDecision rejected by Draft 2020-12 subschema validator
    valid_ov = pc_mod.verify_critic_override(
        "VOID", "ACTIVE", p_n1_active, certificate=base_n1_active, critic_prob=0.80
    )
    bad_ov = copy.deepcopy(valid_ov)
    bad_ov["rogue_override_field"] = True
    bad_ov["decision_code"] = "BYPASSED_UNVERIFIED"
    bad_ov_errs = list(override_validator.iter_errors(bad_ov))
    checks.append(
        {
            "check_id": "schema_malformed_critic_override_decision",
            "expected_codes": ["DRAFT202012_SCHEMA_REJECTED"],
            "observed_code": "DRAFT202012_SCHEMA_REJECTED" if bad_ov_errs else "ACCEPTED_UNEXPECTEDLY",
            "override_permitted": False,
            "incumbent_preserved": True,
            "override_decision_schema_valid": False,
            "certificate_schema_error_count": len(bad_ov_errs),
            "rejected_fail_closed": len(bad_ov_errs) >= 2,
        }
    )

    rejected_count = sum(1 for c in checks if c["rejected_fail_closed"])
    accepted_count = len(checks) - rejected_count
    if accepted_count != 0:
        failed = [c["check_id"] for c in checks if not c["rejected_fail_closed"]]
        raise RuntimeError(f"Adversarial tamper/spoof battery failed fail-closed check on: {failed}")

    return {
        "jsonschema_draft202012_enforced": True,
        "schema_path": "schemas/proof_carrying_grounding.v1.schema.json",
        "total_checks": len(checks),
        "rejected_fail_closed_count": rejected_count,
        "accepted_tamper_count": accepted_count,
        "all_rejected_fail_closed": True,
        "checks": checks,
    }


# ---------------------------------------------------------------------------
# 4. Complete Phase 1 CPU Fixture Audit (128 Prospective Plays)
# ---------------------------------------------------------------------------


def run_cpu_fixture_audit(
    repo_root: Path | None = None,
    *,
    out_path: Path | None = None,
) -> dict[str, Any]:
    """Run full Phase 1 CPU-only fixture audit on the 32 prospective quads (128 plays)."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT

    # 1) Verify Mechanism-04 code/schema immutability pins first
    code_pins = verify_mech04_code_and_schema_pins(root)

    # 2) Verify prospective cohort JSON & manifest hashes
    quads, cohort_manifest, quads_sha, cohort_manifest_sha = _verify_prospective_cohort_files(root)

    # 3) Verify strict prospective disjointness via sibling cohort module
    cohort_mod = _load_prospective_cohort_module(root)
    disjointness = cohort_mod.verify_prospective_disjointness(quads, root, strict=True)

    # 4) Load read-only Mechanism-04 proof-carrying engine, Mechanism-03 witness_counter,
    #    and Mechanism-05 independent exact symbolic solver reference
    pc_mod = _load_proof_carrying_module(root)
    wc_mod = _load_witness_counter_module(root)
    solver_mod = _load_exact_solver_module(root)

    # 5) Adjudicate & unconditionally Draft 2020-12 validate all 128 prospective plays
    structured_total = 0
    structured_verified = 0
    structured_exact = 0
    structured_anchors_present = 0
    structured_certified_overrides = 0
    n4_total = 0
    n4_clean_deferrals = 0
    n4_false_fires = 0
    n4_override_rejections = 0

    wc_n3_total = 0
    wc_n3_verified_exact = 0
    wc_non_n3_total = 0
    wc_non_n3_false_fires = 0

    by_regime_counts: dict[str, dict[str, int]] = {}

    for quad in quads:
        for play in quad["plays"]:
            play_id = str(play["play_id"])
            regime = str(play["nested_regime"])
            passage = str(play["passage"])
            pivot_query = str(play["pivot_query"])
            gt_status = str(play["ground_truth_status"])
            anchors = [str(a) for a in play.get("required_evidence_anchors", [])]

            reg_bucket = by_regime_counts.setdefault(
                regime,
                {
                    "plays": 0,
                    "pc_schema_valid": 0,
                    "pc_verified": 0,
                    "pc_applicable": 0,
                    "pc_exact": 0,
                    "pc_anchors_ok": 0,
                    "wc_applicable": 0,
                    "wc_verified_exact": 0,
                },
            )
            reg_bucket["plays"] += 1

            # Proof-carrying N1/N2/N3 + N4 deferral audit
            cert = pc_mod.adjudicate_proof_carrying(passage, pivot_query)
            schema_errs = pc_mod.validate_certificate_schema(cert)
            if schema_errs:
                raise RuntimeError(
                    f"Draft 2020-12 schema validation failed on {play_id}: {schema_errs}"
                )
            reg_bucket["pc_schema_valid"] += 1

            ver = pc_mod.verify_proof_carrying_certificate(passage, cert)
            if not (
                ver["certificate_verified"]
                and ver["schema_valid"]
                and ver["span_hashes_match"]
                and ver["verdict_consistent"]
            ):
                raise RuntimeError(
                    f"Proof-carrying certificate verification failed on {play_id}: {ver}"
                )
            reg_bucket["pc_verified"] += 1

            if regime in STRUCTURED_REGIMES:
                structured_total += 1
                if not (cert["applicable"] is True and ver["authority_valid"] is True):
                    raise RuntimeError(
                        f"Structured play {play_id} ({regime}) was not bound with valid authority"
                    )
                if cert["regime"] != regime:
                    raise RuntimeError(
                        f"Regime mismatch on {play_id}: expected {regime}, got {cert['regime']}"
                    )
                reg_bucket["pc_applicable"] += 1
                structured_verified += 1

                if cert["verdict"] != gt_status or cert["status"] != gt_status:
                    raise RuntimeError(
                        f"Proof-carrying verdict mismatch on {play_id}: "
                        f"expected {gt_status}, got {cert['verdict']}"
                    )
                reg_bucket["pc_exact"] += 1
                structured_exact += 1

                cited_quotes = "\n".join(str(sp["quote"]) for sp in cert["evidence_spans"])
                missing_anchors = [anc for anc in anchors if anc not in cited_quotes]
                if not anchors or missing_anchors:
                    raise RuntimeError(
                        f"Missing required evidence anchors in certificate spans on {play_id}: "
                        f"{missing_anchors}"
                    )
                reg_bucket["pc_anchors_ok"] += 1
                structured_anchors_present += 1

                # Verify fail-closed critic-override gate permits certified override and rejects None
                alt_incumbent = "ACTIVE" if gt_status == "VOID" else "VOID"
                ov_ok = pc_mod.verify_critic_override(
                    alt_incumbent, gt_status, passage, certificate=cert, critic_prob=0.80
                )
                ov_raw = pc_mod.verify_critic_override(
                    alt_incumbent, gt_status, passage, certificate=None, critic_prob=0.80
                )
                if (
                    ov_ok["override_permitted"] is not True
                    or ov_ok["decision_code"] != "VETO_PERMITTED_CERTIFIED"
                    or ov_raw["override_permitted"] is not False
                    or ov_raw["decision_code"] != "VETO_REJECTED_UNVERIFIED_LOGIT"
                ):
                    raise RuntimeError(f"Critic override gate contract failed on {play_id}")
                structured_certified_overrides += 1

            elif regime == "N4_independent_prose":
                n4_total += 1
                if cert["applicable"] is True:
                    n4_false_fires += 1
                    raise RuntimeError(f"F1 violation: deterministic false fire on N4 play {play_id}")
                if (
                    cert["regime"] != "OUT_OF_SCOPE_FREE_PROSE"
                    or cert["status"] != "ABSTAIN_DEFER_TO_GROUNDED_NEURAL"
                    or cert["verdict"] != "ABSTAIN_DEFER_TO_GROUNDED_NEURAL"
                    or cert["evidence_spans"] != []
                    or cert["authority_binding"]["authority_valid"] is not False
                ):
                    raise RuntimeError(f"Malformed N4 deferral certificate on {play_id}")
                n4_clean_deferrals += 1

                alt_incumbent = "ACTIVE" if gt_status == "VOID" else "VOID"
                ov_n4 = pc_mod.verify_critic_override(
                    alt_incumbent, gt_status, passage, certificate=cert, critic_prob=0.85
                )
                if (
                    ov_n4["override_permitted"] is not False
                    or ov_n4["decision_code"] != "VETO_REJECTED_UNVERIFIED_LOGIT"
                    or ov_n4["final_status"] != alt_incumbent
                ):
                    raise RuntimeError(f"N4 out-of-scope override not rejected fail-closed on {play_id}")
                n4_override_rejections += 1
            else:
                raise RuntimeError(f"Unexpected nested_regime {regime!r} on {play_id}")

            # Read-only Mechanism-03 witness_counter.py audit across ALL 128 plays
            wc_rec = wc_mod.audit_corroboration_witness_count(passage, pivot_query)
            wc_ok = bool(wc_mod.verify_witness_counter_receipt(passage, wc_rec))
            if not wc_ok:
                raise RuntimeError(f"witness_counter verification failed on {play_id}")

            if regime == "N3_corroborated_indirect":
                wc_n3_total += 1
                if not (
                    wc_rec["applicable"] is True
                    and wc_rec["provenance_verified"] is True
                    and wc_rec["status"] == gt_status
                ):
                    raise RuntimeError(
                        f"witness_counter failed N3 play {play_id}: "
                        f"applicable={wc_rec['applicable']}, status={wc_rec['status']}, gt={gt_status}"
                    )
                reg_bucket["wc_applicable"] += 1
                reg_bucket["wc_verified_exact"] += 1
                wc_n3_verified_exact += 1
            else:
                wc_non_n3_total += 1
                if wc_rec["applicable"] is True or wc_rec["status"] != "ABSTAIN":
                    wc_non_n3_false_fires += 1
                    raise RuntimeError(
                        f"witness_counter false fire on non-N3 play {play_id} ({regime}): "
                        f"applicable={wc_rec['applicable']}, status={wc_rec['status']}"
                    )

    if (
        structured_total != 96
        or structured_verified != 96
        or structured_exact != 96
        or structured_anchors_present != 96
        or structured_certified_overrides != 96
    ):
        raise RuntimeError(
            f"Structured N1/N2/N3 audit counts unexpected: "
            f"total={structured_total}, verified={structured_verified}, "
            f"exact={structured_exact}, anchors={structured_anchors_present}"
        )
    if n4_total != 32 or n4_clean_deferrals != 32 or n4_false_fires != 0 or n4_override_rejections != 32:
        raise RuntimeError(
            f"N4 deferral audit counts unexpected: total={n4_total}, "
            f"deferrals={n4_clean_deferrals}, false_fires={n4_false_fires}"
        )
    if (
        wc_n3_total != 32
        or wc_n3_verified_exact != 32
        or wc_non_n3_total != 96
        or wc_non_n3_false_fires != 0
    ):
        raise RuntimeError(
            f"witness_counter audit counts unexpected: n3={wc_n3_verified_exact}/{wc_n3_total}, "
            f"non_n3_false_fires={wc_non_n3_false_fires}/{wc_non_n3_total}"
        )

    # 6) Run fail-closed adversarial tamper & spoof battery
    adversarial_battery = run_adversarial_tamper_and_spoof_checks(root)

    # 7) Benchmark independent exact symbolic solver reference ceiling (128/128 plays, 32/32 quads)
    exact_solver_benchmark = solver_mod.benchmark_suite_exact_solver(quads)

    audit_payload: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-05-cpu-fixture-audit/v1",
        "experiment_id": "COMPACTRSI-MECHANISM-05",
        "execution_environment": {
            "cpu_only_deterministic": True,
            "live_npu_inference_invoked": False,
            "discrete_gpu_vram_mib": 0,
            "paid_llm_api_calls": 0,
            "jsonschema_draft202012_enforced": True,
        },
        "code_and_schema_pins": code_pins,
        "prospective_cohort_pins": {
            "seed_base": int(cohort_manifest.get("seed_base", PROSPECTIVE_SEED_BASE)),
            "n_quads": len(quads),
            "n_plays": PROSPECTIVE_N_PLAYS,
            "quads_path": "experiments/compactrsi_mechanism_05/tasks/mech05_prospective_32quads.json",
            "cohort_manifest_path": "experiments/compactrsi_mechanism_05/tasks/mech05_prospective_32quads_manifest.json",
            "quads_sha256": quads_sha,
            "cohort_manifest_sha256": cohort_manifest_sha,
        },
        "disjointness_audit": disjointness,
        "proof_carrying_audit_128_plays": {
            "total_plays": PROSPECTIVE_N_PLAYS,
            "all_schema_valid_draft202012": True,
            "structured_n1_n2_n3_total": structured_total,
            "structured_n1_n2_n3_verified": structured_verified,
            "structured_n1_n2_n3_exact": structured_exact,
            "structured_n1_n2_n3_required_anchors_present": structured_anchors_present,
            "structured_n1_n2_n3_certified_overrides": structured_certified_overrides,
            "n4_total": n4_total,
            "n4_clean_deferrals": n4_clean_deferrals,
            "n4_deterministic_false_fires": n4_false_fires,
            "n4_out_of_scope_overrides_rejected": n4_override_rejections,
            "by_regime": dict(sorted(by_regime_counts.items())),
        },
        "readonly_mech03_witness_counter_audit_128_plays": {
            "n3_plays_total": wc_n3_total,
            "n3_verified_and_exact": wc_n3_verified_exact,
            "non_n3_plays_total": wc_non_n3_total,
            "non_n3_false_fires": wc_non_n3_false_fires,
            "strict_n3_scope_verified": wc_n3_verified_exact == 32 and wc_non_n3_false_fires == 0,
        },
        "adversarial_tamper_and_spoof_battery": adversarial_battery,
        "exact_solver_reference_benchmark": exact_solver_benchmark,
        "all_cpu_fixtures_passed": True,
    }
    audit_payload["audit_sha256"] = _sha256_canonical(audit_payload)

    target_path = (
        Path(out_path)
        if out_path is not None
        else (root / "experiments" / "compactrsi_mechanism_05" / "receipts" / "mech05_cpu_fixture_audit.json")
    )
    _write_json_lf(target_path, audit_payload)
    return audit_payload


# ---------------------------------------------------------------------------
# 5. Exclusive NPU Lease Manifest Freezing
# ---------------------------------------------------------------------------


def _verify_optional_model_manifest(model_dir: Path | None) -> bool:
    """Verify Nanbeige NPU manifest.json SHA-256 when model_dir or NPU_DELI_MODELS_DIR is present."""
    if model_dir is not None:
        manifest_path = Path(model_dir) / "manifest.json"
        if not manifest_path.is_file():
            raise RuntimeError("Explicit model_dir missing manifest.json")
        actual_sha, _ = _sha256_file_lf(manifest_path)
        if actual_sha != PINNED_NANBEIGE_MODEL_MANIFEST_SHA256:
            raise RuntimeError(
                f"Nanbeige model manifest.json SHA-256 mismatch: "
                f"expected {PINNED_NANBEIGE_MODEL_MANIFEST_SHA256}, got {actual_sha}"
            )
        return True

    env_models_dir = os.environ.get("NPU_DELI_MODELS_DIR")
    if not env_models_dir:
        return False

    base = Path(env_models_dir)
    candidates = (
        base / "nanbeige-4.2-3b-npu" / "manifest.json",
        base / "manifest.json",
        base / "nanbeige-4.2-3b" / "manifest.json",
        base / "Nanbeige4.2-3B-Q4_1-NPU" / "manifest.json",
        base / "Nanbeige4.2-3B" / "manifest.json",
    )
    for cand in candidates:
        if cand.is_file():
            actual_sha, _ = _sha256_file_lf(cand)
            if actual_sha != PINNED_NANBEIGE_MODEL_MANIFEST_SHA256:
                raise RuntimeError(
                    f"Nanbeige model manifest.json SHA-256 mismatch: "
                    f"expected {PINNED_NANBEIGE_MODEL_MANIFEST_SHA256}, got {actual_sha}"
                )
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
    """Freeze pre-execution exclusive AMD XDNA2 NPU lease manifest with full governance pins."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT

    # 1) Verify Mechanism-04 code/schema pins and load verbatim governance sections
    code_pins = verify_mech04_code_and_schema_pins(root)
    prereg_path = root / "experiments" / "compactrsi_mechanism_04" / "preregistration_manifest.json"
    mech04_prereg = json.loads(_read_lf_bytes(prereg_path).decode("utf-8"))

    # 2) Pre-acquisition competing NPU process check (fail-closed unless bypassed for dry-run)
    exclusivity_check = check_competing_npu_processes()
    if require_zero_competing and exclusivity_check["competing_npu_processes_count"] > 0:
        raise RuntimeError(
            "Refusing to freeze exclusive NPU lease while competing NPU processes are active: "
            f"count={exclusivity_check['competing_npu_processes_count']}, "
            f"processes={exclusivity_check['competing_processes']}"
        )

    # 3) Optional on-disk Nanbeige NPU manifest.json SHA-256 verification
    model_manifest_verified_on_disk = _verify_optional_model_manifest(model_dir)

    # 4) Verify prospective cohort files & Phase 1 CPU fixture audit receipt
    _, cohort_manifest, quads_sha, cohort_manifest_sha = _verify_prospective_cohort_files(root)
    resolved_audit_path = (
        Path(audit_path)
        if audit_path is not None
        else (
            root
            / "experiments"
            / "compactrsi_mechanism_05"
            / "receipts"
            / "mech05_cpu_fixture_audit.json"
        )
    )
    if not resolved_audit_path.is_file():
        raise RuntimeError(
            "Missing Phase 1 CPU fixture audit receipt: "
            "experiments/compactrsi_mechanism_05/receipts/mech05_cpu_fixture_audit.json "
            "(run --audit-only first)"
        )
    audit_doc = json.loads(_read_lf_bytes(resolved_audit_path).decode("utf-8"))
    claimed_audit_sha = str(audit_doc.get("audit_sha256", ""))
    recomputed_audit_sha = _sha256_canonical(
        {k: v for k, v in audit_doc.items() if k != "audit_sha256"}
    )
    if not HEX64_RE.match(claimed_audit_sha) or claimed_audit_sha != recomputed_audit_sha:
        raise RuntimeError("Phase 1 CPU fixture audit receipt failed canonical audit_sha256 check")
    if not audit_doc.get("all_cpu_fixtures_passed", False):
        raise RuntimeError("Cannot freeze lease: Phase 1 CPU fixture audit did not pass")
    if audit_doc["prospective_cohort_pins"]["quads_sha256"] != quads_sha:
        raise RuntimeError("CPU fixture audit quads_sha256 does not match on-disk prospective quads")
    if audit_doc["prospective_cohort_pins"]["cohort_manifest_sha256"] != cohort_manifest_sha:
        raise RuntimeError(
            "CPU fixture audit cohort_manifest_sha256 does not match on-disk cohort manifest"
        )
    if audit_doc["proof_carrying_audit_128_plays"]["n4_deterministic_false_fires"] != 0:
        raise RuntimeError("Cannot freeze lease: N4 deterministic false fires != 0")
    if audit_doc["readonly_mech03_witness_counter_audit_128_plays"]["non_n3_false_fires"] != 0:
        raise RuntimeError("Cannot freeze lease: witness_counter non-N3 false fires != 0")
    if audit_doc["adversarial_tamper_and_spoof_battery"]["accepted_tamper_count"] != 0:
        raise RuntimeError("Cannot freeze lease: adversarial tamper battery accepted > 0 tampers")

    # 5) Build exact 5-arm roster (4 deployable + 1 non-deployable exact solver reference)
    solver_mod = _load_exact_solver_module(root)
    deployable_arm_defs: list[dict[str, Any]] = []
    for raw_arm in mech04_prereg["preregistered_arms"]:
        entry = copy.deepcopy(raw_arm)
        entry["non_deployable_reference_ceiling"] = False
        deployable_arm_defs.append(entry)

    exact_solver_arm_def: dict[str, Any] = {
        "arm_id": str(solver_mod.ARM_ID),
        "role": "non_deployable_independent_exact_symbolic_solver_reference",
        "solver_id": str(solver_mod.SOLVER_ID),
        "non_deployable_reference_ceiling": True,
        "excluded_from_deployable_mam02_frontiers": True,
        "intake_binding": (
            "Independent forward-checking exact CSP solver over canonical_csp_spec + "
            "csp_side_spec['pivot_enforced'] with independent verify_assignment cross-check "
            "and UNSAT pivot-sensitivity refutation witness (never reads ground_truth_status)."
        ),
        "neural_pipeline": "none (0 NPU tokens; exposes exact extraction-vs-solving gap)",
        "critic_override_gate": "not_applicable_reference_ceiling",
        "deterministic_replay_cpu_ms_per_play": float(
            solver_mod.DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY
        ),
    }

    all_arms = [*deployable_arm_defs, exact_solver_arm_def]
    deployable_arm_ids = [str(a["arm_id"]) for a in deployable_arm_defs]
    non_deployable_arm_ids = [str(solver_mod.ARM_ID)]
    deployable_neighborhoods = copy.deepcopy(mech04_prereg["preregistered_neighborhoods"])

    # Exact verbatim hypotheses H1-H3 and falsifiers F1-F7 from Mechanism-04 preregistration
    hp = mech04_prereg["preregistered_primary_hypotheses_and_falsifiers"]
    hypotheses_h1_to_h3 = {
        "H1_false_veto_elimination": copy.deepcopy(hp["H1_false_veto_elimination"]),
        "H2_rewrite_invariance_and_pareto_dominance": copy.deepcopy(
            hp["H2_rewrite_invariance_and_pareto_dominance"]
        ),
        "H3_strict_n4_scope_honesty": copy.deepcopy(hp["H3_strict_n4_scope_honesty"]),
    }
    falsifiers_f1_to_f7 = copy.deepcopy(hp["falsifiers"])
    hold_retention_triggers = copy.deepcopy(hp["hold_retention_triggers"])
    review_time_contract = copy.deepcopy(mech04_prereg["review_time_reporting_contract"])

    frozen_prompts = {
        "system_prompt": FROZEN_SYSTEM_PROMPT,
        "suffix_inv_ab": FROZEN_SUFFIX_INV_AB,
        "suffix_inv_ba": FROZEN_SUFFIX_INV_BA,
        "suffix_cur_conflict": FROZEN_SUFFIX_CUR_CONFLICT,
        "suffix_cur_deadlock": FROZEN_SUFFIX_CUR_DEADLOCK,
        "suffix_crit_active": FROZEN_SUFFIX_CRIT_ACTIVE,
    }

    lease_manifest: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-05-npu-exclusive-lease/v1",
        "experiment_id": "COMPACTRSI-MECHANISM-05",
        "lease_status": "FROZEN_BEFORE_LIVE_NPU_EXECUTION",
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
            "model_manifest_verified_on_disk": model_manifest_verified_on_disk,
        },
        "repository_pins": {
            "dexys_npu_runners_commit": str(dexys_commit),
            "evalmath_mechanism_04_commit": EVALMATH_MECH04_COMMIT,
            "evalmath_mechanism_03_commit": EVALMATH_MECH03_COMMIT,
            "bpd_blc23_commit": BPD_BLC23_COMMIT,
            "bpd_blc23_preregistration_sha256": BPD_BLC23_PREREGISTRATION_SHA256,
            "bpd_blc23_cohort_sha256": BPD_BLC23_COHORT_SHA256,
            "mech04_preregistration_sha256": MECH04_PREREGISTRATION_SHA256,
        },
        "sealed_reserve_governance": {
            "blc17_sealed_reserve_status": "STRICTLY_SEALED_UNTOUCHED",
            "blc17_sealed_reserve_evaluated": False,
            "blc17_sealed_reserve_world_count": 72,
            "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
            "cohorts_pooled": False,
        },
        "code_and_schema_pins": {
            "normalization_rule": code_pins["normalization_rule"],
            "n_pinned_files_verified": code_pins["n_pinned_files_verified"],
            "files": code_pins["files"],
        },
        "prospective_cohort_pins": {
            "seed_base": int(cohort_manifest.get("seed_base", PROSPECTIVE_SEED_BASE)),
            "n_quads": PROSPECTIVE_N_QUADS,
            "n_plays": PROSPECTIVE_N_PLAYS,
            "quads_path": "experiments/compactrsi_mechanism_05/tasks/mech05_prospective_32quads.json",
            "cohort_manifest_path": "experiments/compactrsi_mechanism_05/tasks/mech05_prospective_32quads_manifest.json",
            "cpu_fixture_audit_path": "experiments/compactrsi_mechanism_05/receipts/mech05_cpu_fixture_audit.json",
            "quads_sha256": quads_sha,
            "cohort_manifest_sha256": cohort_manifest_sha,
            "cpu_fixture_audit_sha256": claimed_audit_sha,
        },
        "planned_live_npu_execution": {
            "non_n3_plays": 96,
            "n3_deterministic_plays": 32,
            "probes_per_play": 5,
            "total_planned_live_npu_probes": 480,
            "probe_names": list(FROZEN_PROBE_NAMES),
            "n3_witness_counter_non_n3_false_fires": 0,
        },
        "arms": all_arms,
        "deployable_arms": deployable_arm_ids,
        "non_deployable_reference_arms": non_deployable_arm_ids,
        "deployable_neighborhoods": deployable_neighborhoods,
        "bonferroni_multiple_testing_plan": {
            "n_deployable_arms": len(deployable_arm_ids),
            "n_unordered_deployable_pairs": 6,
            "n_frontier_axes": 3,
            "n_bonferroni_tests": 18,
            "familywise_alpha": 0.05,
            "alpha_bonferroni": round(0.05 / 18.0, 6),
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
            "matched_budget_group": "mech05-prospective-npu-quad-8192tok",
            "inference_budget_cap": 8192,
            "per_play_budget_cap": 2048,
        },
        "review_time_reporting_contract": review_time_contract,
        "pre_acquisition_exclusivity_check": exclusivity_check,
        "hypotheses_H1_to_H3": hypotheses_h1_to_h3,
        "falsifiers_F1_to_F7": falsifiers_f1_to_f7,
        "hold_retention_triggers": hold_retention_triggers,
    }
    lease_manifest["lease_manifest_sha256"] = _sha256_canonical(lease_manifest)

    target_path = (
        Path(out_path)
        if out_path is not None
        else (root / "experiments" / "compactrsi_mechanism_05" / "npu_exclusive_lease_manifest.json")
    )
    _write_json_lf(target_path, lease_manifest)
    return lease_manifest


# ---------------------------------------------------------------------------
# 6. CLI Entrypoint
# ---------------------------------------------------------------------------


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--audit-only",
        action="store_true",
        help="Run Phase 1 CPU fixture audit only and write receipts/mech05_cpu_fixture_audit.json.",
    )
    parser.add_argument(
        "--freeze-lease",
        action="store_true",
        help="Verify pins & exclusivity and write npu_exclusive_lease_manifest.json.",
    )
    parser.add_argument(
        "--allow-competing-for-dryrun",
        action="store_true",
        default=False,
        help="Allow lease generation during CPU dry-run even if competing NPU processes exist (default: False).",
    )
    parser.add_argument("--out-audit", type=Path, default=None)
    parser.add_argument("--out-lease", type=Path, default=None)
    parser.add_argument("--model-dir", type=Path, default=None)
    parser.add_argument("--dexys-commit", type=str, default=DEFAULT_DEXYS_COMMIT)
    args = parser.parse_args(argv)

    run_audit = args.audit_only or (not args.audit_only and not args.freeze_lease)
    run_lease = args.freeze_lease or (not args.audit_only and not args.freeze_lease)

    summary_out: dict[str, Any] = {}
    if run_audit:
        audit_doc = run_cpu_fixture_audit(REPO_ROOT, out_path=args.out_audit)
        summary_out["cpu_fixture_audit"] = {
            "audit_sha256": audit_doc["audit_sha256"],
            "all_cpu_fixtures_passed": audit_doc["all_cpu_fixtures_passed"],
            "structured_verified_exact": (
                f"{audit_doc['proof_carrying_audit_128_plays']['structured_n1_n2_n3_exact']}/"
                f"{audit_doc['proof_carrying_audit_128_plays']['structured_n1_n2_n3_total']}"
            ),
            "n4_false_fires": audit_doc["proof_carrying_audit_128_plays"][
                "n4_deterministic_false_fires"
            ],
            "witness_counter_non_n3_false_fires": audit_doc[
                "readonly_mech03_witness_counter_audit_128_plays"
            ]["non_n3_false_fires"],
            "adversarial_accepted_tampers": audit_doc["adversarial_tamper_and_spoof_battery"][
                "accepted_tamper_count"
            ],
            "exact_solver_play_exact": audit_doc["exact_solver_reference_benchmark"][
                "play_exact_fraction"
            ],
            "exact_solver_mean_ms_per_quad": audit_doc["exact_solver_reference_benchmark"][
                "measured_cpu_solve_latency_ms"
            ]["mean_ms_per_quad"],
        }

    if run_lease:
        lease_doc = build_and_write_npu_exclusive_lease_manifest(
            REPO_ROOT,
            out_path=args.out_lease,
            audit_path=args.out_audit,
            require_zero_competing=not args.allow_competing_for_dryrun,
            model_dir=args.model_dir,
            dexys_commit=args.dexys_commit,
        )
        summary_out["npu_exclusive_lease_manifest"] = {
            "lease_manifest_sha256": lease_doc["lease_manifest_sha256"],
            "lease_status": lease_doc["lease_status"],
            "exclusive_npu_available": lease_doc["pre_acquisition_exclusivity_check"][
                "exclusive_npu_available"
            ],
            "competing_npu_processes_count": lease_doc["pre_acquisition_exclusivity_check"][
                "competing_npu_processes_count"
            ],
            "model_manifest_verified_on_disk": lease_doc["model"][
                "model_manifest_verified_on_disk"
            ],
            "n_arms": len(lease_doc["arms"]),
            "deployable_arms": lease_doc["deployable_arms"],
            "non_deployable_reference_arms": lease_doc["non_deployable_reference_arms"],
        }

    print(json.dumps(summary_out, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
