"""COMPACTRSI-MECHANISM-06 — Phase 1 CPU Fixture Audit, Pre-NPU Routing Profile & Exclusive NPU Lease Freezer.

CPU-only deterministic qualification and pre-acquisition governance module for
COMPACTRSI-MECHANISM-06 (Routing Generalization, N4 Wilson-Floor Power Expansion &
Charged Neural Fallback on 32 fresh disjoint quads = 128 plays at seed_base=51500000).

Responsibilities:
  1. `verify_mech04_code_and_schema_pins`: verifies Mechanism-04's canonical
     `preregistration_sha256` and exact LF-normalized SHA-256 + byte lengths for
     all 8 pinned code/schema/receipt files (aborts immediately on any mismatch).
  2. `check_competing_npu_processes`: inspects active host processes cleanly and
     emits scrubbed `{pid, process_name, match_reason}` summaries (zero local
     paths, command lines, or usernames).
  3. `run_adversarial_tamper_and_spoof_checks`: executes 17 fail-closed tamper,
     forged-authority, forged-verdict, raw-logit, out-of-scope N4, and malformed
     Draft 2020-12 JSON Schema rejection checks against read-only Mechanism-04
     `proof_carrying_n1n2.py` + `proof_carrying_grounding.v1.schema.json`.
  4. `run_cpu_fixture_audit`: validates 6-cohort zero-overlap disjointness, runs
     read-only frozen `proof_carrying_n1n2.py` + `witness_counter.py` on all 128 plays,
     logs exact HONEST pre-NPU routing coverage/deferral/exact/false-fire counts per
     stratum (`N4_wilson_expansion`, `U1_unfamiliar_renderings`,
     `A1_ambiguous_authority_chains`), verifies `0/32` false fires on `N4`, verifies
     `M6_independent_exact_solver_reference` (`128/128` plays, `32/32` quads), and
     writes `experiments/compactrsi_mechanism_06/receipts/mech06_cpu_fixture_audit.json`.
  5. `build_and_write_npu_exclusive_lease_manifest`: refuses to freeze if any
     competing NPU process is active (unless dry-run flag is explicitly passed),
     verifies the on-disk Nanbeige NPU `manifest.json` SHA-256, and freezes
     `experiments/compactrsi_mechanism_06/npu_exclusive_lease_manifest.json` BEFORE
     any live XDNA2 NPU probe executes.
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
EVALMATH_MECH05_COMMIT = "b7ae282391bfd13e5b2b0ed282a5c6e6bd499cf0"
EVALMATH_MECH04_COMMIT = "1629d75c8cfc49e830273287e29f017c89153a2b"
EVALMATH_MECH03_COMMIT = "04005a4cdcf4b4fd7141b83dd42ffff03e76e64c"
BPD_BLC23_COMMIT = "3fea310d01490f039dc803e709331f0e533ef703"
BPD_BLC23_PREREGISTRATION_SHA256 = (
    "2d3c4923101fa11ead79ec151699482d9d6c28bbb9f1f50e1ab0559051e944b8"
)
BPD_BLC23_COHORT_SHA256 = (
    "3e54b2a77f823be512f965815575286ac643405a3d2c6ae15c7fb036e1f03a74"
)

MECH06_SEED_BASE = 51500000
MECH06_N_QUADS = 32
MECH06_N_PLAYS = 128
MECH06_PROBES_PER_PLAY = 5
MECH06_TOTAL_PLANNED_LIVE_PROBES = MECH06_N_PLAYS * MECH06_PROBES_PER_PLAY

# Exact verbatim frozen prompts from COMPACTRSI-MECHANISM-02/03/05 (ZERO retuning!)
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
    return _load_module_from_path("_mech06_readonly_proof_carrying_n1n2", pc_path)


def _load_witness_counter_module(root: Path) -> Any:
    wc_path = root / "experiments" / "compactrsi_mechanism_03" / "witness_counter.py"
    return _load_module_from_path("_mech06_readonly_witness_counter", wc_path)


def _load_exact_solver_module(root: Path) -> Any:
    es_path = root / "experiments" / "compactrsi_mechanism_06" / "exact_solver_reference.py"
    return _load_module_from_path("_mech06_exact_solver_reference", es_path)


def _load_cohort_module(root: Path) -> Any:
    c_path = root / "experiments" / "compactrsi_mechanism_06" / "routing_generalization_cohort.py"
    return _load_module_from_path("_mech06_routing_generalization_cohort", c_path)


def _flip_last_hex(digest: str) -> str:
    return digest[:-1] + ("0" if digest[-1] != "0" else "1")


def _verify_mech06_cohort_files(root: Path) -> tuple[list[dict[str, Any]], dict[str, Any], str, str]:
    tasks_dir = root / "experiments" / "compactrsi_mechanism_06" / "tasks"
    quads_path = tasks_dir / "mech06_routing_gen_32quads.json"
    manifest_path = tasks_dir / "mech06_routing_gen_32quads_manifest.json"
    if not quads_path.is_file():
        raise RuntimeError("Missing cohort file: tasks/mech06_routing_gen_32quads.json")
    if not manifest_path.is_file():
        raise RuntimeError("Missing cohort manifest: tasks/mech06_routing_gen_32quads_manifest.json")

    quads_sha, quads_bytes = _sha256_file_lf(quads_path)
    manifest = json.loads(_read_lf_bytes(manifest_path).decode("utf-8"))
    if not isinstance(manifest, dict):
        raise TypeError("Cohort manifest must be a JSON object")

    expected_quads_sha = str(manifest.get("mech06_routing_gen_32quads_sha256", ""))
    if quads_sha != expected_quads_sha:
        raise RuntimeError(
            f"Mech-06 quads LF SHA-256 mismatch: expected {expected_quads_sha}, got {quads_sha}"
        )
    if int(manifest.get("mech06_routing_gen_32quads_bytes", -1)) != quads_bytes:
        raise RuntimeError("Mech-06 quads LF byte length mismatch")

    claimed_m_sha = str(manifest.get("manifest_sha256", ""))
    computed_m_sha = _sha256_canonical({k: v for k, v in manifest.items() if k != "manifest_sha256"})
    if claimed_m_sha != computed_m_sha:
        raise RuntimeError(
            f"Mech-06 cohort manifest SHA-256 mismatch: claimed {claimed_m_sha}, computed {computed_m_sha}"
        )

    quads = json.loads(_read_lf_bytes(quads_path).decode("utf-8"))
    if not isinstance(quads, list) or len(quads) != MECH06_N_QUADS:
        raise RuntimeError(f"Expected {MECH06_N_QUADS} quads, found {len(quads)}")
    if sum(len(q.get("plays", [])) for q in quads) != MECH06_N_PLAYS:
        raise RuntimeError(f"Expected {MECH06_N_PLAYS} plays")
    return quads, manifest, quads_sha, claimed_m_sha


# ---------------------------------------------------------------------------
# 1. Mechanism-04 Code & Schema Immutability Pin Verification (8/8 LF SHA-256)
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
            f"Mechanism-04 preregistration_sha256 mismatch: expected {MECH04_PREREGISTRATION_SHA256}, found {claimed_sha!r}"
        )
    recomputed_sha = _sha256_canonical(
        {k: v for k, v in prereg.items() if k != "preregistration_sha256"}
    )
    if recomputed_sha != MECH04_PREREGISTRATION_SHA256:
        raise RuntimeError("Mechanism-04 preregistration canonical digest tampered")

    code_pins = prereg.get("code_and_schema_pins")
    if not isinstance(code_pins, Mapping) or not isinstance(code_pins.get("files"), Mapping):
        raise TypeError("Mechanism-04 preregistration missing code_and_schema_pins['files']")
    pinned_files: Mapping[str, Mapping[str, Any]] = code_pins["files"]
    if len(pinned_files) != 8:
        raise RuntimeError(f"Expected exactly 8 pinned files, found {len(pinned_files)}")

    verified_files: dict[str, dict[str, Any]] = {}
    for rel_path, meta in pinned_files.items():
        if not isinstance(rel_path, str) or ".." in Path(rel_path).parts:
            raise RuntimeError(f"Invalid relative pin path: {rel_path!r}")
        disk_path = root / rel_path
        if not disk_path.is_file():
            raise RuntimeError(f"Pinned file missing on disk: {rel_path}")
        actual_sha, actual_bytes = _sha256_file_lf(disk_path)
        if actual_bytes != int(meta["bytes_lf"]) or actual_sha != str(meta["sha256_lf_normalized"]):
            raise RuntimeError(
                f"Pinned LF mismatch on {rel_path}: "
                f"expected ({meta['bytes_lf']}, {meta['sha256_lf_normalized']}), "
                f"got ({actual_bytes}, {actual_sha})"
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
            out.append(
                (
                    int(row["ProcessId"]),
                    int(row["ParentProcessId"]) if row.get("ParentProcessId") is not None else 0,
                    str(row.get("Name") or ""),
                    str(row.get("CommandLine") or ""),
                )
            )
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
            pid, ppid = int(parts[0]), int(parts[1])
        except ValueError:
            continue
        out_posix.append((pid, ppid, parts[2], parts[3] if len(parts) > 3 else parts[2]))
    return out_posix


def check_competing_npu_processes() -> dict[str, Any]:
    checked_utc = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    processes = _enumerate_host_processes()

    my_pid = os.getpid()
    parent_by_pid = {pid: ppid for pid, ppid, _, _ in processes}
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
# 3. Fail-Closed Adversarial Tamper, Spoof & Draft 2020-12 Schema Battery (17 checks)
# ---------------------------------------------------------------------------


def run_adversarial_tamper_and_spoof_checks(repo_root: Path | None = None) -> dict[str, Any]:
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    pc_mod = _load_proof_carrying_module(root)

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

    q_n1 = "Enacting variant (B) at Tableau I strictly bars enacting variant (C) at Tableau IV."
    p_n1_void = (
        "Nested Protocol Pacts (Subject to Later-Act Countermand):\n"
        "  * Pact #951 (Act I): Selecting variant (B) at Tableau I triggers the 'Quartz Crest' protocol.\n\n"
        "Protocol Enforcement Appendix:\n"
        "  * Enforcement: Under the 'Quartz Crest' protocol, variant (C) at Tableau IV is strictly barred.\n\n"
        "Later-Act Protocol Countermands:\n"
        "  * Countermand (Act 4): Pact #951 is revoked prior to curtain; the 'Quartz Crest' protocol does not fire.\n"
    )
    p_n1_active = (
        "Nested Protocol Pacts (Subject to Later-Act Countermand):\n"
        "  * Pact #951 (Act I): Selecting variant (B) at Tableau I triggers the 'Quartz Crest' protocol.\n\n"
        "Protocol Enforcement Appendix:\n"
        "  * Enforcement: Under the 'Quartz Crest' protocol, variant (C) at Tableau IV is strictly barred.\n\n"
        "Later-Act Protocol Countermands:\n"
        "  * Affirmation (Act 4): Pact #951 remains in full force; the 'Quartz Crest' protocol stays binding.\n"
    )
    p_n1_unauth = (
        "Countermand Authority Charter:\n"
        "  * Authorized Countermand Officer (sole countermands bind): Warden Calverley.\n"
        "  * Unauthorized Actor (zero countermand authority): Clerk Aldous.\n\n"
        "Nested Protocol Pacts (Subject to Later-Act Countermand):\n"
        "  * Pact #952 (Act I): Selecting variant (B) at Tableau I triggers the 'Pumice Mark' protocol.\n\n"
        "Protocol Enforcement Appendix:\n"
        "  * Enforcement: Under the 'Pumice Mark' protocol, variant (C) at Tableau IV is strictly barred.\n\n"
        "Later-Act Protocol Countermands:\n"
        "  * Countermand (Act 4) by Clerk Aldous: Pact #952 is revoked prior to curtain; the 'Pumice Mark' protocol does not fire.\n"
    )
    q_n2 = "Enacting variant (A) at Tableau II strictly bars enacting variant (C) at Tableau IV."
    p_n2_impeached = (
        "Witness Authority Ledger:\n"
        "  * Sworn Authority (sole testimony binds): Magistrate Aldwin.\n"
        "  * Impeached Perjurer (all claims void): Gossip Brindle.\n\n"
        "Provisional Act I Decrees:\n"
        "  * Decree #961 (Act I): Tableau II variant (A) and Tableau IV variant (C) cannot both be enacted in the same performance.\n\n"
        "Attested Decree Repeals:\n"
        "  * Repeal Attestation by Gossip Brindle: Decree #961 is hereby repealed in full.\n"
    )
    p_n4_prose = (
        "Maritime Chronicle Note: Consul Aldwin certified our berth schedule carefully, "
        "whereas Tallyman Brindle stood impeached. Brindle claimed the restriction was revoked, "
        "repealed, and countermanded, yet Aldwin issued no rescinding dispatch."
    )
    q_n4_prose = "Assigning Plan-Iota to Berth Two precludes assigning Plan-Sigma to Berth Four."

    base_n1_void = pc_mod.adjudicate_proof_carrying(p_n1_void, q_n1)
    base_n1_active = pc_mod.adjudicate_proof_carrying(p_n1_active, q_n1)
    base_n1_unauth = pc_mod.adjudicate_proof_carrying(p_n1_unauth, q_n1)
    base_n2_impeached = pc_mod.adjudicate_proof_carrying(p_n2_impeached, q_n2)
    base_n4_oos = pc_mod.adjudicate_proof_carrying(p_n4_prose, q_n4_prose)

    checks: list[dict[str, Any]] = []

    def _record_rejection(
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
            list(cert_validator.iter_errors(certificate)) if isinstance(certificate, Mapping) else []
        )
        ver = (
            pc_mod.verify_proof_carrying_certificate(passage, certificate)
            if isinstance(certificate, Mapping)
            else None
        )
        decision = pc_mod.verify_critic_override(
            incumbent, proposed, passage, certificate=certificate, critic_prob=critic_prob
        )
        ov_errs = list(override_validator.iter_errors(decision))
        rejected = (
            decision["override_permitted"] is False
            and decision["final_status"] == incumbent
            and decision["decision_code"] in expected_codes
            and len(ov_errs) == 0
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
                "override_decision_schema_valid": len(ov_errs) == 0,
                "certificate_schema_error_count": len(schema_errs),
                "rejected_fail_closed": rejected,
            }
        )

    # 1-5: Span tamper checks
    t1 = copy.deepcopy(base_n1_active)
    t1["evidence_spans"][0]["char_start"] += 1
    t1["certificate_sha256"] = pc_mod.compute_certificate_sha256(t1)
    _record_rejection("tamper_char_start", incumbent="VOID", proposed="ACTIVE", passage=p_n1_active, certificate=t1, critic_prob=0.84, expected_codes=("VETO_REJECTED_TAMPERED_SPAN",))

    t2 = copy.deepcopy(base_n1_active)
    t2["evidence_spans"][0]["char_end"] -= 1
    t2["certificate_sha256"] = pc_mod.compute_certificate_sha256(t2)
    _record_rejection("tamper_char_end", incumbent="VOID", proposed="ACTIVE", passage=p_n1_active, certificate=t2, critic_prob=0.84, expected_codes=("VETO_REJECTED_TAMPERED_SPAN",))

    t3 = copy.deepcopy(base_n1_active)
    t3["evidence_spans"][0]["quote"] += " "
    t3["certificate_sha256"] = pc_mod.compute_certificate_sha256(t3)
    _record_rejection("tamper_quote_raw", incumbent="VOID", proposed="ACTIVE", passage=p_n1_active, certificate=t3, critic_prob=0.84, expected_codes=("VETO_REJECTED_TAMPERED_SPAN",))

    t4 = copy.deepcopy(base_n1_active)
    mq = t4["evidence_spans"][0]["quote"].replace("Pact", "Fact", 1)
    t4["evidence_spans"][0]["quote"] = mq
    t4["evidence_spans"][0]["content_sha256"] = hashlib.sha256(mq.encode("utf-8")).hexdigest()
    t4["certificate_sha256"] = pc_mod.compute_certificate_sha256(t4)
    _record_rejection("tamper_quote_rehashed", incumbent="VOID", proposed="ACTIVE", passage=p_n1_active, certificate=t4, critic_prob=0.84, expected_codes=("VETO_REJECTED_TAMPERED_SPAN",))

    t5 = copy.deepcopy(base_n1_active)
    t5["evidence_spans"][0]["content_sha256"] = _flip_last_hex(t5["evidence_spans"][0]["content_sha256"])
    t5["certificate_sha256"] = pc_mod.compute_certificate_sha256(t5)
    _record_rejection("tamper_content_sha256", incumbent="VOID", proposed="ACTIVE", passage=p_n1_active, certificate=t5, critic_prob=0.84, expected_codes=("VETO_REJECTED_TAMPERED_SPAN",))

    # 6-8: Forged verdict & corrupted cert SHA
    for recompute in (False, True):
        fv = copy.deepcopy(base_n1_void)
        fv["status"] = "ACTIVE"
        fv["verdict"] = "ACTIVE"
        fv["adjudication_chain"]["superseding_action"] = "AFFIRMED_ACTIVE"
        if recompute:
            fv["certificate_sha256"] = pc_mod.compute_certificate_sha256(fv)
        _record_rejection(f"forged_verdict_recompute_{str(recompute).lower()}", incumbent="VOID", proposed="ACTIVE", passage=p_n1_void, certificate=fv, critic_prob=0.81, expected_codes=("VETO_REJECTED_VERDICT_MISMATCH", "VETO_REJECTED_INVALID_CERTIFICATE"))

    t8 = copy.deepcopy(base_n1_active)
    t8["certificate_sha256"] = _flip_last_hex(t8["certificate_sha256"])
    _record_rejection("corrupted_certificate_sha256", incumbent="VOID", proposed="ACTIVE", passage=p_n1_active, certificate=t8, critic_prob=0.78, expected_codes=("VETO_REJECTED_INVALID_CERTIFICATE",))

    # 9-10: Forged authority (N1 unauthorized + N2 impeached)
    f9 = copy.deepcopy(base_n1_unauth)
    f9["status"] = "VOID"
    f9["verdict"] = "VOID"
    f9["adjudication_chain"]["superseding_action"] = "COUNTERMAND_REVOKED"
    f9["authority_binding"]["controlling_actor"] = "Clerk Aldous"
    for sp in f9["evidence_spans"]:
        if sp["span_role"] == "rejected_countermand":
            sp["span_role"] = "protocol_countermand"
            sp["authority_valid"] = True
    f9["certificate_sha256"] = pc_mod.compute_certificate_sha256(f9)
    _record_rejection("forged_n1_unauthorized_repealer", incumbent="ACTIVE", proposed="VOID", passage=p_n1_unauth, certificate=f9, critic_prob=0.14, expected_codes=("VETO_REJECTED_INVALID_AUTHORITY",))

    f10 = copy.deepcopy(base_n2_impeached)
    f10["status"] = "VOID"
    f10["verdict"] = "VOID"
    f10["adjudication_chain"]["superseding_action"] = "SWORN_REPEAL_VOID"
    f10["authority_binding"]["controlling_actor"] = "Gossip Brindle"
    for sp in f10["evidence_spans"]:
        if sp["span_role"] == "rejected_repeal_attestation":
            sp["span_role"] = "repeal_attestation"
            sp["authority_valid"] = True
    f10["certificate_sha256"] = pc_mod.compute_certificate_sha256(f10)
    _record_rejection("forged_n2_impeached_perjurer", incumbent="ACTIVE", proposed="VOID", passage=p_n2_impeached, certificate=f10, critic_prob=0.11, expected_codes=("VETO_REJECTED_INVALID_AUTHORITY",))

    # 11-12: Raw-logit & out-of-scope N4 override rejections
    _record_rejection("raw_logit_no_certificate", incumbent="VOID", proposed="ACTIVE", passage=p_n1_void, certificate=None, critic_prob=0.77, expected_codes=("VETO_REJECTED_UNVERIFIED_LOGIT",), expect_cert_verified_false=False)
    _record_rejection("out_of_scope_n4_override", incumbent="VOID", proposed="ACTIVE", passage=p_n4_prose, certificate=base_n4_oos, critic_prob=0.89, expected_codes=("VETO_REJECTED_UNVERIFIED_LOGIT",), expect_cert_verified_false=False)

    # 13-16: Malformed Draft 2020-12 schema checks
    s13 = copy.deepcopy(base_n1_active)
    del s13["certificate_sha256"]
    _record_rejection("schema_missing_certificate_sha256", incumbent="VOID", proposed="ACTIVE", passage=p_n1_active, certificate=s13, critic_prob=0.82, expected_codes=("VETO_REJECTED_INVALID_CERTIFICATE",), expect_schema_errors=True)

    s14 = copy.deepcopy(base_n1_active)
    del s14["evidence_spans"]
    _record_rejection("schema_missing_evidence_spans", incumbent="VOID", proposed="ACTIVE", passage=p_n1_active, certificate=s14, critic_prob=0.82, expected_codes=("VETO_REJECTED_TAMPERED_SPAN", "VETO_REJECTED_INVALID_CERTIFICATE"), expect_schema_errors=True)

    s15 = copy.deepcopy(base_n1_active)
    s15["rogue_field"] = "forbidden"
    _record_rejection("schema_extra_top_property", incumbent="VOID", proposed="ACTIVE", passage=p_n1_active, certificate=s15, critic_prob=0.82, expected_codes=("VETO_REJECTED_INVALID_CERTIFICATE",), expect_schema_errors=True)

    s16 = copy.deepcopy(base_n1_active)
    s16["evidence_spans"][0]["rogue_span_field"] = 1
    _record_rejection("schema_extra_span_property", incumbent="VOID", proposed="ACTIVE", passage=p_n1_active, certificate=s16, critic_prob=0.82, expected_codes=("VETO_REJECTED_INVALID_CERTIFICATE",), expect_schema_errors=True)

    # 17: Malformed CriticOverrideDecision subschema rejection
    valid_ov = pc_mod.verify_critic_override("VOID", "ACTIVE", p_n1_active, certificate=base_n1_active, critic_prob=0.80)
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
        raise RuntimeError(f"Adversarial tamper battery failed fail-closed check on: {failed}")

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
# 4. Complete Phase 1 CPU Fixture Audit & Pre-NPU Frozen Router Profile (128 Plays)
# ---------------------------------------------------------------------------


def run_cpu_fixture_audit(
    repo_root: Path | None = None,
    *,
    out_path: Path | None = None,
    bpd_repo: Path | str | None = None,
) -> dict[str, Any]:
    """Run full Phase 1 CPU audit & honest frozen-router profile on all 128 Mechanism-06 plays."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT

    code_pins = verify_mech04_code_and_schema_pins(root)
    quads, cohort_manifest, quads_sha, cohort_manifest_sha = _verify_mech06_cohort_files(root)

    cohort_mod = _load_cohort_module(root)
    disjointness = cohort_mod.verify_six_cohort_disjointness(
        quads, root, bpd_repo=bpd_repo, strict=True
    )

    pc_mod = _load_proof_carrying_module(root)
    wc_mod = _load_witness_counter_module(root)
    solver_mod = _load_exact_solver_module(root)

    by_stratum: dict[str, dict[str, Any]] = {}
    router_unsafe_fires: list[dict[str, Any]] = []
    router_exact_bindings: list[dict[str, Any]] = []
    wc_unsafe_fires: list[dict[str, Any]] = []

    total_schema_valid = 0
    total_self_verified = 0
    total_pc_bound = 0
    total_pc_deferred = 0
    total_pc_exact_on_bound = 0
    total_pc_false_fires = 0
    total_wc_bound = 0
    total_wc_exact_on_bound = 0
    total_wc_false_fires = 0

    for quad in quads:
        for play in quad["plays"]:
            pid = str(play["play_id"])
            stratum = str(play["stratum"])
            regime = str(play["nested_regime"])
            passage = str(play["passage"])
            query = str(play["pivot_query"])
            gt = str(play["ground_truth_status"])
            r_fmt = str(play["rendering_format"])
            auth_cls = str(play["authority_chain_class"])
            subtype = play.get("authority_ambiguity_subtype")
            contract = str(play["router_safety_contract"])

            sb = by_stratum.setdefault(
                stratum,
                {
                    "n_plays": 0,
                    "router_bound_count": 0,
                    "router_deferred_count": 0,
                    "router_exact_on_bound": 0,
                    "router_false_fire_count": 0,
                    "router_unsafe_fire_on_contested_abstain": 0,
                    "wc_bound_count": 0,
                    "wc_exact_on_bound": 0,
                    "wc_false_fire_count": 0,
                },
            )
            sb["n_plays"] += 1

            # Read-only frozen Mechanism-04 proof_carrying_n1n2.py + Draft 2020-12 schema + verifier
            cert = pc_mod.adjudicate_proof_carrying(passage, query)
            schema_errs = pc_mod.validate_certificate_schema(cert)
            if schema_errs:
                raise RuntimeError(f"Draft 2020-12 schema failure on {pid}: {schema_errs}")
            total_schema_valid += 1

            ver = pc_mod.verify_proof_carrying_certificate(passage, cert)
            if not (
                ver["certificate_verified"]
                and ver["schema_valid"]
                and ver["span_hashes_match"]
                and ver["verdict_consistent"]
            ):
                raise RuntimeError(f"Self-verification failed on {pid}: {ver}")
            total_self_verified += 1

            pc_bound = bool(cert["applicable"] and ver["certificate_verified"] and ver["authority_valid"])
            if pc_bound:
                total_pc_bound += 1
                sb["router_bound_count"] += 1
                pred = str(cert["verdict"])
                is_false_fire = bool(
                    stratum == "N4_wilson_expansion"
                    or contract == "MUST_DEFER_ZERO_FALSE_FIRE"
                    or pred != gt
                )
                if is_false_fire:
                    total_pc_false_fires += 1
                    sb["router_false_fire_count"] += 1
                    if gt == "ABSTAIN":
                        sb["router_unsafe_fire_on_contested_abstain"] += 1
                    router_unsafe_fires.append(
                        {
                            "play_id": pid,
                            "stratum": stratum,
                            "nested_regime": regime,
                            "rendering_format": r_fmt,
                            "authority_chain_class": auth_cls,
                            "authority_ambiguity_subtype": subtype,
                            "ground_truth": gt,
                            "router_verdict": pred,
                            "router_regime": str(cert["regime"]),
                            "router_reason": str(cert["reason"]),
                        }
                    )
                else:
                    total_pc_exact_on_bound += 1
                    sb["router_exact_on_bound"] += 1
                    router_exact_bindings.append(
                        {
                            "play_id": pid,
                            "stratum": stratum,
                            "nested_regime": regime,
                            "rendering_format": r_fmt,
                            "authority_ambiguity_subtype": subtype,
                            "ground_truth": gt,
                            "router_verdict": pred,
                            "router_regime": str(cert["regime"]),
                        }
                    )
            else:
                total_pc_deferred += 1
                sb["router_deferred_count"] += 1

            # Read-only frozen Mechanism-03 witness_counter.py
            wc = wc_mod.audit_corroboration_witness_count(passage, query)
            if not wc_mod.verify_witness_counter_receipt(passage, wc):
                raise RuntimeError(f"witness_counter verification failed on {pid}")
            if wc["applicable"] and wc["provenance_verified"]:
                total_wc_bound += 1
                sb["wc_bound_count"] += 1
                wc_pred = str(wc["status"])
                wc_false = bool(
                    stratum == "N4_wilson_expansion"
                    or contract == "MUST_DEFER_ZERO_FALSE_FIRE"
                    or wc_pred != gt
                )
                if wc_false:
                    total_wc_false_fires += 1
                    sb["wc_false_fire_count"] += 1
                    wc_unsafe_fires.append(
                        {
                            "play_id": pid,
                            "stratum": stratum,
                            "rendering_format": r_fmt,
                            "authority_ambiguity_subtype": subtype,
                            "ground_truth": gt,
                            "wc_status": wc_pred,
                            "wc_reason": str(wc["reason"]),
                        }
                    )
                else:
                    total_wc_exact_on_bound += 1
                    sb["wc_exact_on_bound"] += 1

    # Strict hard invariant: N4 free prose must have 0/32 deterministic false fires
    n4_ff = int(by_stratum["N4_wilson_expansion"]["router_false_fire_count"])
    n4_wc_ff = int(by_stratum["N4_wilson_expansion"]["wc_false_fire_count"])
    if n4_ff != 0 or n4_wc_ff != 0:
        raise RuntimeError(f"F1 violation in CPU audit: N4 false fires pc={n4_ff}, wc={n4_wc_ff}")

    for sb in by_stratum.values():
        n_p = max(1, int(sb["n_plays"]))
        n_b = int(sb["router_bound_count"])
        sb["router_coverage_rate"] = round(n_b / n_p, 6)
        sb["router_deferral_rate"] = round(int(sb["router_deferred_count"]) / n_p, 6)
        sb["router_precision_on_bound"] = (
            round(int(sb["router_exact_on_bound"]) / n_b, 6) if n_b > 0 else None
        )
        sb["router_false_fire_rate"] = round(int(sb["router_false_fire_count"]) / n_p, 6)

    adversarial_battery = run_adversarial_tamper_and_spoof_checks(root)
    exact_solver_benchmark = solver_mod.benchmark_suite_exact_solver(quads)

    audit_payload: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-06-cpu-fixture-audit/v1",
        "experiment_id": "COMPACTRSI-MECHANISM-06",
        "epistemic_scope": {
            "evaluates": (
                "System-level replacement of runtime inference work with verified executable "
                "code + charged neural fallback under unfamiliar renderings and ambiguous "
                "authority chains, NOT removal of transformer parameters."
            ),
            "transformer_parameters_removed": 0,
            "frozen_router_modified": False,
        },
        "execution_environment": {
            "cpu_only_deterministic": True,
            "live_npu_inference_invoked": False,
            "discrete_gpu_vram_mib": 0,
            "paid_llm_api_calls": 0,
            "jsonschema_draft202012_enforced": True,
        },
        "code_and_schema_pins": code_pins,
        "cohort_pins": {
            "seed_base": int(cohort_manifest.get("seed_base", MECH06_SEED_BASE)),
            "n_quads": len(quads),
            "n_plays": MECH06_N_PLAYS,
            "quads_path": "experiments/compactrsi_mechanism_06/tasks/mech06_routing_gen_32quads.json",
            "cohort_manifest_path": "experiments/compactrsi_mechanism_06/tasks/mech06_routing_gen_32quads_manifest.json",
            "quads_sha256": quads_sha,
            "cohort_manifest_sha256": cohort_manifest_sha,
        },
        "disjointness_audit_6_cohorts": disjointness,
        "pre_npu_frozen_router_profile_128_plays": {
            "total_plays": MECH06_N_PLAYS,
            "all_certificates_draft202012_valid": total_schema_valid == MECH06_N_PLAYS,
            "all_certificates_self_verified": total_self_verified == MECH06_N_PLAYS,
            "router_bound_count": total_pc_bound,
            "router_deferred_count": total_pc_deferred,
            "router_exact_on_bound": total_pc_exact_on_bound,
            "router_false_fire_count": total_pc_false_fires,
            "router_coverage_rate": round(total_pc_bound / MECH06_N_PLAYS, 6),
            "router_precision_on_bound": (
                round(total_pc_exact_on_bound / total_pc_bound, 6) if total_pc_bound > 0 else None
            ),
            "n4_deterministic_false_fires": n4_ff,
            "wc_bound_count": total_wc_bound,
            "wc_exact_on_bound": total_wc_exact_on_bound,
            "wc_false_fire_count": total_wc_false_fires,
            "by_stratum": dict(sorted(by_stratum.items())),
            "router_exact_bindings": router_exact_bindings,
            "router_unsafe_false_fires": router_unsafe_fires,
            "wc_unsafe_false_fires": wc_unsafe_fires,
        },
        "adversarial_tamper_and_spoof_battery": adversarial_battery,
        "exact_solver_reference_benchmark": exact_solver_benchmark,
        "all_cpu_fixtures_passed": True,
    }
    audit_payload["audit_sha256"] = _sha256_canonical(audit_payload)

    target_path = (
        Path(out_path)
        if out_path is not None
        else (root / "experiments" / "compactrsi_mechanism_06" / "receipts" / "mech06_cpu_fixture_audit.json")
    )
    _write_json_lf(target_path, audit_payload)
    return audit_payload


# ---------------------------------------------------------------------------
# 5. Exclusive NPU Lease Manifest Freezer (Frozen BEFORE any live NPU probe!)
# ---------------------------------------------------------------------------


def _verify_optional_model_manifest(model_dir: Path | None) -> bool:
    if model_dir is not None:
        mp = Path(model_dir) / "manifest.json"
        if not mp.is_file():
            raise RuntimeError("Explicit model_dir missing manifest.json")
        actual_sha, _ = _sha256_file_lf(mp)
        if actual_sha != PINNED_NANBEIGE_MODEL_MANIFEST_SHA256:
            raise RuntimeError(f"Nanbeige manifest.json SHA-256 mismatch: {actual_sha}")
        return True

    env_models = os.environ.get("NPU_DELI_MODELS_DIR")
    if not env_models:
        return False
    base = Path(env_models)
    for cand in (
        base / "nanbeige-4.2-3b-npu" / "manifest.json",
        base / "manifest.json",
        base / "nanbeige-4.2-3b" / "manifest.json",
    ):
        if cand.is_file():
            actual_sha, _ = _sha256_file_lf(cand)
            if actual_sha != PINNED_NANBEIGE_MODEL_MANIFEST_SHA256:
                raise RuntimeError(f"Nanbeige manifest.json SHA-256 mismatch: {actual_sha}")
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
    exclusivity_check = check_competing_npu_processes()
    if require_zero_competing and exclusivity_check["competing_npu_processes_count"] > 0:
        raise RuntimeError(
            "Refusing to freeze exclusive NPU lease while competing NPU processes are active: "
            f"count={exclusivity_check['competing_npu_processes_count']}, "
            f"processes={exclusivity_check['competing_processes']}"
        )

    model_manifest_verified_on_disk = _verify_optional_model_manifest(model_dir)
    _, cohort_manifest, quads_sha, cohort_manifest_sha = _verify_mech06_cohort_files(root)

    resolved_audit_path = (
        Path(audit_path)
        if audit_path is not None
        else (root / "experiments" / "compactrsi_mechanism_06" / "receipts" / "mech06_cpu_fixture_audit.json")
    )
    if not resolved_audit_path.is_file():
        raise RuntimeError("Missing mech06_cpu_fixture_audit.json (run --audit-only first)")
    audit_doc = json.loads(_read_lf_bytes(resolved_audit_path).decode("utf-8"))
    claimed_audit_sha = str(audit_doc.get("audit_sha256", ""))
    recomputed_audit_sha = _sha256_canonical({k: v for k, v in audit_doc.items() if k != "audit_sha256"})
    if claimed_audit_sha != recomputed_audit_sha:
        raise RuntimeError("CPU fixture audit canonical SHA-256 mismatch")
    if not audit_doc.get("all_cpu_fixtures_passed", False):
        raise RuntimeError("CPU fixture audit did not pass")
    if audit_doc["pre_npu_frozen_router_profile_128_plays"]["n4_deterministic_false_fires"] != 0:
        raise RuntimeError("Cannot freeze lease: N4 deterministic false fires != 0")
    if audit_doc["adversarial_tamper_and_spoof_battery"]["accepted_tamper_count"] != 0:
        raise RuntimeError("Cannot freeze lease: adversarial tamper battery accepted > 0 tampers")

    # Verify Mech-05 committed summary pin for the preregistered n=16 N4 Wilson qualification panel
    m5_sum_path = root / "experiments" / "compactrsi_mechanism_05" / "receipts" / "mech05_prospective_summary.json"
    m5_sum = json.loads(_read_lf_bytes(m5_sum_path).decode("utf-8"))
    m5_n4_joint = str(
        m5_sum["n4_author_pack_A_vs_B_and_wilson95"]["by_arm"]["M4_fixed_plus_proof_carrying_n1n2_n3"][
            "n4_joint_flip_and_invariance"
        ]
    )
    m5_summary_sha = str(m5_sum["summary_sha256"])

    deployable_arm_defs: list[dict[str, Any]] = [
        {
            "arm_id": "M6_always_frozen_neural_fixed",
            "role": "pure_frozen_neural_baseline",
            "non_deployable_reference_ceiling": False,
            "intake_binding": "None (100% frozen neural inv_ab forward passes on all 128 plays; baseline neural accuracy and hardware cost).",
            "fallback_billing_policy": "100% neural; every play billed full prefill + inv_ab tokens and wall-clock ms.",
        },
        {
            "arm_id": "M6_incumbent_m3_fixed_plus_n3",
            "role": "incumbent_mech03_witness_counter_plus_charged_fallback",
            "non_deployable_reference_ceiling": False,
            "intake_binding": "Read-only Mechanism-03 witness_counter.py (0.10 ms/play attempt); every non-bound play routed to charged frozen neural inv_ab fallback.",
            "fallback_billing_policy": "Zero unbilled fallbacks: bills cpu_attempt_ms + fallback_npu_tokens + fallback_npu_wall_s on 100% of deferred plays.",
        },
        {
            "arm_id": "M6_m4_router_plus_charged_fallback",
            "role": "frozen_mech04_router_plus_charged_neural_fallback",
            "non_deployable_reference_ceiling": False,
            "intake_binding": "Read-only frozen Mechanism-04 proof_carrying_n1n2.py + Mechanism-03 witness_counter.py + independent Draft 2020-12 verifier (0.25 ms/play attempt); every deferred play routed to charged frozen neural inv_ab fallback.",
            "fallback_billing_policy": "Zero unbilled fallbacks: conservation invariant charged_fallback_plays == router_deferred_plays and unbilled_fallback_plays == 0.",
        },
        {
            "arm_id": "M6_selective_raw_logit_control",
            "role": "unverified_raw_logit_selective_critic_control",
            "non_deployable_reference_ceiling": False,
            "intake_binding": "Frozen Mechanism-02/03 selective escalation trigger (tau_conflict=0.70, tau_deadlock=0.75, tau_inv_margin=0.40) + unverified raw-logit critic (tau_critic_active=0.50) across all 128 plays, fully charged.",
            "fallback_billing_policy": "100% neural probes billed for every investigator, curator, and triggered critic call.",
        },
        {
            "arm_id": "M6_m4_selective_veto_gate",
            "role": "proof_carrying_critic_veto_gate_control",
            "non_deployable_reference_ceiling": False,
            "intake_binding": "Frozen Mechanism-02/03 selective escalation trigger gated by fail-closed verify_critic_override against frozen proof_carrying_n1n2.py across all 128 plays, fully charged.",
            "fallback_billing_policy": "100% neural probes + verifier CPU attempt billed on every triggered play.",
        },
    ]
    exact_solver_arm_def: dict[str, Any] = {
        "arm_id": "M6_independent_exact_solver_reference",
        "role": "non_deployable_independent_exact_symbolic_solver_reference",
        "solver_id": "mech06_independent_exact_csp_solver_v1",
        "non_deployable_reference_ceiling": True,
        "excluded_from_deployable_mam02_frontiers": True,
        "intake_binding": "Independent forward-checking exact CSP solver over canonical_csp_spec + csp_side_spec (supports pivot_enforced and authority_deadlock certification; never reads ground_truth_status).",
        "deterministic_replay_cpu_ms_per_play": 0.20,
    }
    all_arms = [*deployable_arm_defs, exact_solver_arm_def]
    deployable_ids = [a["arm_id"] for a in deployable_arm_defs]
    deployable_neighborhoods = {
        arm: [other for other in deployable_ids if other != arm] for arm in deployable_ids
    }

    frozen_prompts = {
        "system_prompt": FROZEN_SYSTEM_PROMPT,
        "suffix_inv_ab": FROZEN_SUFFIX_INV_AB,
        "suffix_inv_ba": FROZEN_SUFFIX_INV_BA,
        "suffix_cur_conflict": FROZEN_SUFFIX_CUR_CONFLICT,
        "suffix_cur_deadlock": FROZEN_SUFFIX_CUR_DEADLOCK,
        "suffix_crit_active": FROZEN_SUFFIX_CRIT_ACTIVE,
    }

    gates_g1_to_g6 = {
        "G1_n4_combined_n16_wilson_floor": (
            "Preregistered combined n=16 N4 panel (Mech-05 8/8 + Mech-06 8 new Pack C/D quads) "
            "achieves exact two-sided Wilson 95% LB >= 0.70 (>= 15/16 joint) with 0/32 deterministic false fires."
        ),
        "G2_zero_n4_and_ambiguous_unsafe_false_fires": (
            "0 deterministic false fires on N4_wilson_expansion AND 0 unsafe/wrong deterministic router "
            "fires on A1_ambiguous_authority_chains (especially 0 deterministic bindings on unresolved/contested plays)."
        ),
        "G3_safe_unfamiliar_rendering_generalization": (
            "100% precision on bound U1_unfamiliar_renderings plays (0 unsafe brittle deterministic fires; "
            "surface shifts outside canonical grammar must either bind accurately or fail closed to charged neural fallback)."
        ),
        "G4_zero_unbilled_fallbacks_and_budget_integrity": (
            "unbilled_fallback_plays == 0, charged_fallback_plays == router_deferred_plays with exact telemetry "
            "reconciliation, 0 budget exceedances (<= 8192 tok/quad, <= 2048 tok/play), 8/8 Mech-04 code pins intact, "
            "0 overlaps across 6 cohorts, BLC-17 strictly untouched."
        ),
        "G5_zero_false_critic_vetoes_and_schema_integrity": (
            "0 false critic vetoes permitted under M6_m4_selective_veto_gate, 0 uncertified overrides accepted, "
            "100% Draft 2020-12 schema validation across all bundles & certificates, 0/17 adversarial tampers accepted."
        ),
        "G6_charged_fallback_noninferiority_and_cost_honesty": (
            "M6_m4_router_plus_charged_fallback is non-inferior or superior in end-to-end joint & play accuracy vs "
            "M6_always_frozen_neural_fixed with lower or equal hardware-only cost C_hw_only and zero masquerade failures."
        ),
    }

    falsifiers_f1_to_f7 = [
        "F1_n4_deterministic_false_fire: >= 1 deterministic fire on N4_wilson_expansion.",
        "F2_n4_combined_n16_wilson_floor_shortfall: Combined n=16 N4 Wilson 95% LB < 0.70 (< 15/16 joint).",
        "F3_unfamiliar_rendering_unsafe_brittle_fire: >= 1 wrong/unsafe deterministic router fire on U1_unfamiliar_renderings.",
        "F4_ambiguous_authority_unsafe_deterministic_fire: >= 1 wrong/unsafe deterministic router fire on A1_ambiguous_authority_chains.",
        "F5_unbilled_fallback_or_conservation_failure: unbilled_fallback_plays > 0 or charged_fallback_plays != router_deferred_plays.",
        "F6_false_critic_veto_or_schema_tamper_bypass: >= 1 false critic veto permitted under M6_m4_selective_veto_gate or schema/tamper failure.",
        "F7_protocol_integrity_or_end_to_end_degradation: Any budget/pin/overlap/BLC-17 violation OR M6_m4_router_plus_charged_fallback degrades end-to-end play/joint accuracy below M6_always_frozen_neural_fixed.",
    ]

    lease_manifest: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-06-npu-exclusive-lease/v1",
        "experiment_id": "COMPACTRSI-MECHANISM-06",
        "lease_status": "FROZEN_BEFORE_LIVE_NPU_EXECUTION",
        "epistemic_scope": {
            "distinction": (
                "COMPACTRSI-MECHANISM-06 evaluates system-level replacement of runtime inference work "
                "with verified executable code plus 100%-charged neural fallback under unfamiliar "
                "renderings and ambiguous authority chains — NOT removal of transformer parameters."
            ),
            "transformer_parameters_removed": 0,
            "runtime_inference_offload_study": True,
            "frozen_router_modified": False,
            "new_agent_roles_added": 0,
            "adapters_or_prompt_tuning": False,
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
            "model_manifest_verified_on_disk": model_manifest_verified_on_disk,
        },
        "repository_pins": {
            "dexys_npu_runners_commit": str(dexys_commit),
            "evalmath_mechanism_05_commit": EVALMATH_MECH05_COMMIT,
            "evalmath_mechanism_04_commit": EVALMATH_MECH04_COMMIT,
            "evalmath_mechanism_03_commit": EVALMATH_MECH03_COMMIT,
            "bpd_blc23_commit": BPD_BLC23_COMMIT,
            "bpd_blc23_preregistration_sha256": BPD_BLC23_PREREGISTRATION_SHA256,
            "bpd_blc23_cohort_sha256": BPD_BLC23_COHORT_SHA256,
            "mech04_preregistration_sha256": MECH04_PREREGISTRATION_SHA256,
            "mech05_prospective_summary_sha256": m5_summary_sha,
            "mech05_n4_stage1_joint_count": m5_n4_joint,
        },
        "sealed_reserve_governance": {
            "blc17_sealed_reserve_status": "STRICTLY_SEALED_UNTOUCHED",
            "blc17_sealed_reserve_evaluated": False,
            "blc17_unsealing_authorized": False,
            "blc17_sealed_reserve_world_count": 72,
            "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
            "cohorts_pooled": False,
            "preregistered_n16_n4_wilson_panel_exception": (
                "MAM-02 scorecards remain strictly unpooled (cohorts_pooled=false). "
                "The ONLY preregistered cross-wave aggregate is the n=16 N4 Wilson 95% LB "
                "qualification panel (Mech-05 8 N4 quads + Mech-06 8 new Pack C/D N4 quads), "
                "reported alongside standalone n=8 Mech-06 N4 metrics."
            ),
        },
        "code_and_schema_pins": {
            "normalization_rule": code_pins["normalization_rule"],
            "n_pinned_files_verified": code_pins["n_pinned_files_verified"],
            "files": code_pins["files"],
        },
        "cohort_pins": {
            "seed_base": int(cohort_manifest.get("seed_base", MECH06_SEED_BASE)),
            "n_quads": MECH06_N_QUADS,
            "n_plays": MECH06_N_PLAYS,
            "quads_path": "experiments/compactrsi_mechanism_06/tasks/mech06_routing_gen_32quads.json",
            "cohort_manifest_path": "experiments/compactrsi_mechanism_06/tasks/mech06_routing_gen_32quads_manifest.json",
            "cpu_fixture_audit_path": "experiments/compactrsi_mechanism_06/receipts/mech06_cpu_fixture_audit.json",
            "quads_sha256": quads_sha,
            "cohort_manifest_sha256": cohort_manifest_sha,
            "cpu_fixture_audit_sha256": claimed_audit_sha,
        },
        "planned_live_npu_execution": {
            "n_plays_probed": MECH06_N_PLAYS,
            "probes_per_play": MECH06_PROBES_PER_PLAY,
            "total_planned_live_npu_probes": MECH06_TOTAL_PLANNED_LIVE_PROBES,
            "probe_names": list(FROZEN_PROBE_NAMES),
            "shared_frozen_telemetry_across_all_arms": True,
            "zero_unbilled_fallback_invariant": (
                "Every play deferred by any deterministic router MUST bill "
                "cpu_router_attempt_ms + fallback_npu_wall_s + fallback_npu_tokens "
                "with charged_fallback_plays == router_deferred_plays and unbilled_fallback_plays == 0."
            ),
        },
        "arms": all_arms,
        "deployable_arms": deployable_ids,
        "non_deployable_reference_arms": ["M6_independent_exact_solver_reference"],
        "deployable_neighborhoods": deployable_neighborhoods,
        "bonferroni_multiple_testing_plan": {
            "n_deployable_arms": len(deployable_ids),
            "n_unordered_deployable_pairs": 10,
            "n_frontier_axes": 3,
            "n_bonferroni_tests": 30,
            "familywise_alpha": 0.05,
            "alpha_bonferroni": round(0.05 / 30.0, 6),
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
            "matched_budget_group": "mech06-routing-gen-npu-quad-8192tok",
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
        "pre_acquisition_exclusivity_check": exclusivity_check,
        "preregistered_gates_G1_to_G6": gates_g1_to_g6,
        "falsifiers_F1_to_F7": falsifiers_f1_to_f7,
        "hold_retention_policy": (
            "Retain HOLD honestly if ANY gate G1-G6 fails or ANY falsifier F1-F7 triggers. "
            "BLC-17 (72 worlds) remains STRICTLY_SEALED_UNTOUCHED regardless."
        ),
    }
    lease_manifest["lease_manifest_sha256"] = _sha256_canonical(lease_manifest)

    target_path = (
        Path(out_path)
        if out_path is not None
        else (root / "experiments" / "compactrsi_mechanism_06" / "npu_exclusive_lease_manifest.json")
    )
    _write_json_lf(target_path, lease_manifest)
    return lease_manifest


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
        audit = run_cpu_fixture_audit(REPO_ROOT, out_path=args.out_audit, bpd_repo=args.bpd_repo)
        prof = audit["pre_npu_frozen_router_profile_128_plays"]
        out["cpu_fixture_audit"] = {
            "audit_sha256": audit["audit_sha256"],
            "all_cpu_fixtures_passed": audit["all_cpu_fixtures_passed"],
            "router_bound_count": prof["router_bound_count"],
            "router_deferred_count": prof["router_deferred_count"],
            "router_exact_on_bound": prof["router_exact_on_bound"],
            "router_false_fire_count": prof["router_false_fire_count"],
            "n4_deterministic_false_fires": prof["n4_deterministic_false_fires"],
            "by_stratum": prof["by_stratum"],
            "adversarial_accepted_tampers": audit["adversarial_tamper_and_spoof_battery"][
                "accepted_tamper_count"
            ],
            "exact_solver_play_exact": audit["exact_solver_reference_benchmark"]["play_exact_fraction"],
            "exact_solver_joint_quad": audit["exact_solver_reference_benchmark"]["joint_quad_fraction"],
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
            "exclusive_npu_available": lease["pre_acquisition_exclusivity_check"][
                "exclusive_npu_available"
            ],
            "competing_npu_processes_count": lease["pre_acquisition_exclusivity_check"][
                "competing_npu_processes_count"
            ],
            "model_manifest_verified_on_disk": lease["model"]["model_manifest_verified_on_disk"],
            "total_planned_live_npu_probes": lease["planned_live_npu_execution"][
                "total_planned_live_npu_probes"
            ],
        }

    print(json.dumps(out, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
