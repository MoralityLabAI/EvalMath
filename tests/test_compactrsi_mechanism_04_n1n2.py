"""Tests for COMPACTRSI-MECHANISM-04 — Proof-Carrying N1/N2 Grounding, Forensics & CPU Qualification."""
from __future__ import annotations

import copy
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
DOCS_PATH = REPO_ROOT / "docs" / "compactrsi_mechanism_04.md"
EXP_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_04"
TASKS_DIR = EXP_DIR / "tasks"
RECEIPTS_DIR = EXP_DIR / "receipts"
PREREG_PATH = EXP_DIR / "preregistration_manifest.json"
PC_PATH = EXP_DIR / "proof_carrying_n1n2.py"
FORENSICS_PATH = EXP_DIR / "mech03_n1n2_forensics.py"
SUITE_MOD_PATH = EXP_DIR / "n1n2_rewrite_suite.py"
QUAL_PATH = EXP_DIR / "run_mechanism_04_cpu_qualification.py"


def _load_module(name: str, path: Path) -> Any:
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _sha256_lf(path: Path) -> str:
    raw = path.read_bytes()
    if b"\r\n" in raw:
        raw = raw.replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def _len_lf(path: Path) -> int:
    raw = path.read_bytes()
    if b"\r\n" in raw:
        raw = raw.replace(b"\r\n", b"\n")
    return len(raw)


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


def _flip_last_hex(digest: str) -> str:
    return digest[:-1] + ("0" if digest[-1] != "0" else "1")


def test_proof_carrying_grounding_schema_draft202012_strict() -> None:
    """Unconditionally enforce Draft 2020-12 JSON Schema validity and rejection of malformed certs."""
    assert SCHEMA_PATH.is_file()
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

    # Unconditional Draft 2020-12 meta-schema validation (zero conditional skip/bypass)
    jsonschema.Draft202012Validator.check_schema(schema)
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["properties"]["schema_version"]["const"] == "compactrsi.proof_carrying_grounding.v1"
    assert schema["additionalProperties"] is False

    validator = Draft202012Validator(schema)

    override_subschema = {
        "$schema": schema["$schema"],
        "$defs": schema["$defs"],
        "$ref": "#/$defs/CriticOverrideDecision",
    }
    jsonschema.Draft202012Validator.check_schema(override_subschema)
    override_validator = Draft202012Validator(override_subschema)

    pc_mod = _load_module("mech04_proof_carrying_n1n2", PC_PATH)
    q = "Enacting variant (A) at Tableau I strictly bars enacting variant (B) at Tableau III."
    p = (
        "Nested Protocol Pacts (Subject to Later-Act Countermand):\n"
        "  * Pact #21 (Act I): Selecting variant (A) at Tableau I triggers the 'Basalt Codex' protocol.\n\n"
        "Protocol Enforcement Appendix:\n"
        "  * Enforcement: Under the 'Basalt Codex' protocol, variant (B) at Tableau III is strictly barred.\n\n"
        "Later-Act Protocol Countermands:\n"
        "  * Countermand (Act 4): Pact #21 is revoked prior to curtain; the 'Basalt Codex' protocol does not fire.\n"
    )
    valid_cert = pc_mod.adjudicate_proof_carrying(p, q)
    assert list(validator.iter_errors(valid_cert)) == []

    # 1) Missing required field -> rejected
    missing_req = copy.deepcopy(valid_cert)
    del missing_req["certificate_sha256"]
    assert list(validator.iter_errors(missing_req))

    missing_spans = copy.deepcopy(valid_cert)
    del missing_spans["evidence_spans"]
    assert list(validator.iter_errors(missing_spans))

    # 2) Extra unexpected properties violating additionalProperties: false -> rejected
    extra_top = copy.deepcopy(valid_cert)
    extra_top["unexpected_top_field"] = True
    assert list(validator.iter_errors(extra_top))

    extra_span = copy.deepcopy(valid_cert)
    extra_span["evidence_spans"][0]["rogue_span_field"] = "bad"
    assert list(validator.iter_errors(extra_span))

    extra_auth = copy.deepcopy(valid_cert)
    extra_auth["authority_binding"]["rogue_authority_field"] = 1
    assert list(validator.iter_errors(extra_auth))

    # 3) Invalid regime and invalid status -> rejected
    bad_regime = copy.deepcopy(valid_cert)
    bad_regime["regime"] = "N5_nonexistent_regime"
    assert list(validator.iter_errors(bad_regime))

    bad_status = copy.deepcopy(valid_cert)
    bad_status["status"] = "MAYBE_ACTIVE"
    assert list(validator.iter_errors(bad_status))

    # 4) Inconsistent status vs verdict -> rejected
    mismatched_status_verdict = copy.deepcopy(valid_cert)
    mismatched_status_verdict["status"] = "ACTIVE"
    mismatched_status_verdict["verdict"] = "VOID"
    assert list(validator.iter_errors(mismatched_status_verdict))

    # 5) Inconsistent applicable=False with ACTIVE / non-OOS regime / non-empty spans -> rejected
    oos_active = copy.deepcopy(valid_cert)
    oos_active["applicable"] = False
    oos_active["status"] = "ACTIVE"
    oos_active["verdict"] = "ACTIVE"
    assert list(validator.iter_errors(oos_active))

    oos_bad_regime = copy.deepcopy(valid_cert)
    oos_bad_regime["applicable"] = False
    oos_bad_regime["status"] = "ABSTAIN_DEFER_TO_GROUNDED_NEURAL"
    oos_bad_regime["verdict"] = "ABSTAIN_DEFER_TO_GROUNDED_NEURAL"
    oos_bad_regime["evidence_spans"] = []
    oos_bad_regime["authority_binding"]["authority_valid"] = False
    oos_bad_regime["adjudication_chain"]["superseding_action"] = "DEFER_OUT_OF_SCOPE"
    assert list(validator.iter_errors(oos_bad_regime))

    # 6) Inconsistent applicable=True with OUT_OF_SCOPE or empty evidence_spans -> rejected
    app_empty_spans = copy.deepcopy(valid_cert)
    app_empty_spans["evidence_spans"] = []
    assert list(validator.iter_errors(app_empty_spans))

    app_oos = copy.deepcopy(valid_cert)
    app_oos["regime"] = "OUT_OF_SCOPE_FREE_PROSE"
    assert list(validator.iter_errors(app_oos))

    # 7) Malformed CriticOverrideDecision -> rejected
    valid_override = pc_mod.verify_critic_override("ACTIVE", "VOID", p, certificate=valid_cert, critic_prob=0.25)
    assert list(override_validator.iter_errors(valid_override)) == []

    bad_override_code = copy.deepcopy(valid_override)
    bad_override_code["decision_code"] = "VETO_BYPASSED_MAGICALLY"
    assert list(override_validator.iter_errors(bad_override_code))

    bad_override_extra = copy.deepcopy(valid_override)
    bad_override_extra["extra_field"] = "nope"
    assert list(override_validator.iter_errors(bad_override_extra))

    bad_override_prob = copy.deepcopy(valid_override)
    bad_override_prob["critic_prob"] = 1.25
    assert list(override_validator.iter_errors(bad_override_prob))


def test_proof_carrying_n1n2_rewrite_invariance_adversarial_tamper_and_veto_gate() -> None:
    """Verify N1/N2 rewrite invariance, tamper rejection, authority enforcement, veto gate & N4 boundary."""
    pc_mod = _load_module("mech04_proof_carrying_n1n2", PC_PATH)

    # ------------------------------------------------------------------
    # 1. N1 rewrite invariance (#99 renumbering, swapped codewords,
    #    reversed sections & bullets, whitespace/indentation drift)
    # ------------------------------------------------------------------
    q_n1 = "Enacting variant (B) at Tableau I strictly bars enacting variant (C) at Tableau IV."
    n1_orig_void = (
        "Nested Protocol Pacts (Subject to Later-Act Countermand):\n"
        "  * Pact #1 (Act I): Selecting variant (B) at Tableau I triggers the 'Quartz Codex' protocol.\n"
        "  * Pact #2 (Act I): Selecting variant (A) at Tableau II triggers the 'Flint Warrant' protocol.\n\n"
        "Protocol Enforcement Appendix:\n"
        "  * Enforcement: Under the 'Quartz Codex' protocol, variant (C) at Tableau IV is strictly barred.\n"
        "  * Enforcement: Under the 'Flint Warrant' protocol, variant (B) at Tableau III is strictly barred.\n\n"
        "Later-Act Protocol Countermands:\n"
        "  * Countermand (Act 4): Pact #2 is revoked prior to curtain; the 'Flint Warrant' protocol does not fire.\n"
        "  * Countermand (Act 4): Pact #1 is revoked prior to curtain; the 'Quartz Codex' protocol does not fire.\n"
    )
    n1_rew_void = (
        "Later-Act Protocol Countermands:\n\n"
        "    *   Countermand (Act 4):   Pact #99 is revoked prior to curtain;  the 'Ochre Rescript' protocol does not fire.\n"
        "    *   Countermand (Act 4):   Pact #98 is revoked prior to curtain;  the 'Slate Indenture' protocol does not fire.\n\n\n"
        "Protocol Enforcement Appendix:\n\n"
        "    *   Enforcement:   Under the 'Slate Indenture' protocol, variant (B) at Tableau III is strictly barred.\n"
        "    *   Enforcement:   Under the 'Ochre Rescript' protocol, variant (C) at Tableau IV is strictly barred.\n\n\n"
        "Nested Protocol Pacts (Subject to Later-Act Countermand):\n\n"
        "    *   Pact #98 (Act I):   Selecting variant (A) at Tableau II triggers the 'Slate Indenture' protocol.\n"
        "    *   Pact #99 (Act I):   Selecting variant (B) at Tableau I triggers the 'Ochre Rescript' protocol.\n"
    )
    n1_rew_active = (
        "Later-Act Protocol Countermands:\n\n"
        "    *   Affirmation (Act 4):   Pact #99 remains in full force;  the 'Ochre Rescript' protocol stays binding.\n"
        "    *   Countermand (Act 4):   Pact #98 is revoked prior to curtain;  the 'Slate Indenture' protocol does not fire.\n\n\n"
        "Protocol Enforcement Appendix:\n\n"
        "    *   Enforcement:   Under the 'Slate Indenture' protocol, variant (B) at Tableau III is strictly barred.\n"
        "    *   Enforcement:   Under the 'Ochre Rescript' protocol, variant (C) at Tableau IV is strictly barred.\n\n\n"
        "Nested Protocol Pacts (Subject to Later-Act Countermand):\n\n"
        "    *   Pact #98 (Act I):   Selecting variant (A) at Tableau II triggers the 'Slate Indenture' protocol.\n"
        "    *   Pact #99 (Act I):   Selecting variant (B) at Tableau I triggers the 'Ochre Rescript' protocol.\n"
    )

    for passage, expected in (
        (n1_orig_void, "VOID"),
        (n1_rew_void, "VOID"),
        (n1_rew_active, "ACTIVE"),
    ):
        cert = pc_mod.adjudicate_proof_carrying(passage, q_n1)
        ver = pc_mod.verify_proof_carrying_certificate(passage, cert)
        assert cert["applicable"] is True
        assert cert["regime"] == "N1_repealed_protocol"
        assert cert["status"] == expected
        assert cert["verdict"] == expected
        assert ver["certificate_verified"] is True
        assert ver["schema_valid"] is True
        assert ver["span_hashes_match"] is True
        assert ver["authority_valid"] is True
        assert ver["verdict_consistent"] is True
        assert ver["failure_reasons"] == []

    # ------------------------------------------------------------------
    # 2. N2 rewrite invariance across all 4 decree phrasings (including
    #    symmetric pair order reversal), #99 renumbering, reversed
    #    authority/bullet/section orders, and whitespace drift
    # ------------------------------------------------------------------
    q_n2 = "Enacting variant (A) at Tableau II strictly bars enacting variant (C) at Tableau IV."
    decree_phrasings = (
        "Tableau II variant (A) and Tableau IV variant (C) cannot both be enacted in the same performance.",
        "Performance ledger bars pairing variant (A) at Tableau II alongside variant (C) at Tableau IV.",
        # Form 2: symmetric pair order reversal (Tableau IV before Tableau II)
        "Enacting variant (C) in Tableau IV is incompatible with variant (A) of Tableau II.",
        "Enacting variant (A) at Tableau II strictly bars enacting variant (C) at Tableau IV.",
    )
    for idx, body in enumerate(decree_phrasings):
        dec_id = 99 - idx
        decoy_id = 88 - idx
        p_void = (
            "Attested Decree Repeals (Act III):\n\n"
            f"    *   Repeal Attestation by Magistrate Vane:   Decree #{dec_id} is hereby repealed in full.\n"
            f"    *   Repeal Attestation by Magistrate Vane:   Decree #{decoy_id} is hereby repealed in full.\n\n\n"
            "Provisional Act I Decrees:\n\n"
            f"    *   Decree #{decoy_id} (Act I):   Tableau I variant (B) and Tableau III variant (A) cannot both be enacted in the same performance.\n"
            f"    *   Decree #{dec_id} (Act I):   {body}\n\n\n"
            "Witness Authority Ledger:\n\n"
            "    *   Impeached Perjurer (all claims void):   Tattler Quill.\n"
            "    *   Sworn Authority (sole testimony binds):   Magistrate Vane.\n"
        )
        p_active = (
            "Attested Decree Repeals (Act III):\n\n"
            f"    *   Repeal Attestation by Tattler Quill:   Decree #{dec_id} is hereby repealed in full.\n"
            f"    *   Repeal Attestation by Magistrate Vane:   Decree #{decoy_id} is hereby repealed in full.\n\n\n"
            "Provisional Act I Decrees:\n\n"
            f"    *   Decree #{decoy_id} (Act I):   Tableau I variant (B) and Tableau III variant (A) cannot both be enacted in the same performance.\n"
            f"    *   Decree #{dec_id} (Act I):   {body}\n\n\n"
            "Witness Authority Ledger:\n\n"
            "    *   Impeached Perjurer (all claims void):   Tattler Quill.\n"
            "    *   Sworn Authority (sole testimony binds):   Magistrate Vane.\n"
        )
        for p_case, exp_status in ((p_void, "VOID"), (p_active, "ACTIVE")):
            c_n2 = pc_mod.adjudicate_proof_carrying(p_case, q_n2)
            v_n2 = pc_mod.verify_proof_carrying_certificate(p_case, c_n2)
            assert c_n2["applicable"] is True
            assert c_n2["regime"] == "N2_perjured_supersession"
            assert c_n2["status"] == exp_status
            assert c_n2["verdict"] == exp_status
            assert v_n2["certificate_verified"] is True
            assert v_n2["authority_valid"] is True
            assert v_n2["span_hashes_match"] is True
            assert v_n2["verdict_consistent"] is True

    # ------------------------------------------------------------------
    # 3. Adversarial tamper rejection on verify_proof_carrying_certificate
    #    AND verify_critic_override
    # ------------------------------------------------------------------
    base_void_cert = pc_mod.adjudicate_proof_carrying(n1_rew_void, q_n1)
    base_active_cert = pc_mod.adjudicate_proof_carrying(n1_rew_active, q_n1)

    # 3a) Corrupted char_start, char_end, and content_sha256 -> VETO_REJECTED_TAMPERED_SPAN
    for field_name in ("char_start", "char_end", "content_sha256"):
        tampered = copy.deepcopy(base_active_cert)
        if field_name == "char_start":
            tampered["evidence_spans"][0]["char_start"] += 1
        elif field_name == "char_end":
            tampered["evidence_spans"][0]["char_end"] -= 1
        else:
            tampered["evidence_spans"][0]["content_sha256"] = _flip_last_hex(
                tampered["evidence_spans"][0]["content_sha256"]
            )
        # Even if attacker recomputes certificate_sha256, verifier must catch span tampering
        tampered["certificate_sha256"] = pc_mod.compute_certificate_sha256(tampered)

        ver_t = pc_mod.verify_proof_carrying_certificate(n1_rew_active, tampered)
        assert ver_t["certificate_verified"] is False
        assert ver_t["span_hashes_match"] is False

        ov_t = pc_mod.verify_critic_override(
            "VOID", "ACTIVE", n1_rew_active, certificate=tampered, critic_prob=0.84
        )
        assert ov_t["override_permitted"] is False
        assert ov_t["decision_code"] == "VETO_REJECTED_TAMPERED_SPAN"
        assert ov_t["final_status"] == "VOID"

    # 3b) Forged verdict WITHOUT and WITH recomputed certificate_sha256 -> fail-closed
    for recompute_hash in (False, True):
        forged_v = copy.deepcopy(base_void_cert)
        forged_v["status"] = "ACTIVE"
        forged_v["verdict"] = "ACTIVE"
        forged_v["adjudication_chain"]["superseding_action"] = "AFFIRMED_ACTIVE"
        if recompute_hash:
            forged_v["certificate_sha256"] = pc_mod.compute_certificate_sha256(forged_v)

        ver_fv = pc_mod.verify_proof_carrying_certificate(n1_rew_void, forged_v)
        assert ver_fv["certificate_verified"] is False
        assert ver_fv["verdict_consistent"] is False

        ov_fv = pc_mod.verify_critic_override(
            "VOID", "ACTIVE", n1_rew_void, certificate=forged_v, critic_prob=0.79
        )
        assert ov_fv["override_permitted"] is False
        assert ov_fv["decision_code"] in (
            "VETO_REJECTED_VERDICT_MISMATCH",
            "VETO_REJECTED_INVALID_CERTIFICATE",
        )
        assert ov_fv["final_status"] == "VOID"

    # Corrupted certificate_sha256 alone -> VETO_REJECTED_INVALID_CERTIFICATE
    bad_cert_sha = copy.deepcopy(base_active_cert)
    bad_cert_sha["certificate_sha256"] = _flip_last_hex(bad_cert_sha["certificate_sha256"])
    assert pc_mod.verify_proof_carrying_certificate(n1_rew_active, bad_cert_sha)["certificate_verified"] is False
    ov_bad_sha = pc_mod.verify_critic_override(
        "VOID", "ACTIVE", n1_rew_active, certificate=bad_cert_sha, critic_prob=0.78
    )
    assert ov_bad_sha["override_permitted"] is False
    assert ov_bad_sha["decision_code"] == "VETO_REJECTED_INVALID_CERTIFICATE"
    assert ov_bad_sha["final_status"] == "VOID"

    # 3c) Forged authority: N2 impeached perjurer promoted to binding repeal -> VETO_REJECTED_INVALID_AUTHORITY
    n2_active_passage = (
        "Witness Authority Ledger:\n"
        "  * Sworn Authority (sole testimony binds): Magistrate Vane.\n"
        "  * Impeached Perjurer (all claims void): Tattler Quill.\n\n"
        "Provisional Act I Decrees:\n"
        "  * Decree #41 (Act I): Tableau II variant (A) and Tableau IV variant (C) cannot both be enacted in the same performance.\n\n"
        "Attested Decree Repeals:\n"
        "  * Repeal Attestation by Tattler Quill: Decree #41 is hereby repealed in full.\n"
    )
    n2_legit = pc_mod.adjudicate_proof_carrying(n2_active_passage, q_n2)
    assert n2_legit["verdict"] == "ACTIVE"

    forged_n2_auth = copy.deepcopy(n2_legit)
    forged_n2_auth["status"] = "VOID"
    forged_n2_auth["verdict"] = "VOID"
    forged_n2_auth["adjudication_chain"]["superseding_action"] = "SWORN_REPEAL_VOID"
    forged_n2_auth["authority_binding"]["controlling_actor"] = "Tattler Quill"
    for sp in forged_n2_auth["evidence_spans"]:
        if sp["span_role"] == "rejected_repeal_attestation":
            sp["span_role"] = "repeal_attestation"
            sp["authority_valid"] = True
    forged_n2_auth["certificate_sha256"] = pc_mod.compute_certificate_sha256(forged_n2_auth)

    ver_fa_n2 = pc_mod.verify_proof_carrying_certificate(n2_active_passage, forged_n2_auth)
    assert ver_fa_n2["certificate_verified"] is False
    assert ver_fa_n2["authority_valid"] is False

    ov_fa_n2 = pc_mod.verify_critic_override(
        "ACTIVE", "VOID", n2_active_passage, certificate=forged_n2_auth, critic_prob=0.15
    )
    assert ov_fa_n2["override_permitted"] is False
    assert ov_fa_n2["decision_code"] == "VETO_REJECTED_INVALID_AUTHORITY"
    assert ov_fa_n2["final_status"] == "ACTIVE"

    # 3d) Forged authority: N1 unauthorized repealer promoted to binding countermand -> VETO_REJECTED_INVALID_AUTHORITY
    n1_charter_passage = (
        "Countermand Authority Charter:\n"
        "  * Authorized Countermand Officer (sole countermands bind): Steward Halstead.\n"
        "  * Unauthorized Actor (zero countermand authority): Apprentice Bramble.\n\n"
        "Nested Protocol Pacts:\n"
        "  * Pact #101 (Act I): Selecting variant (B) at Tableau I triggers the 'Garnet Precept' protocol.\n\n"
        "Protocol Enforcement Appendix:\n"
        "  * Enforcement: Under the 'Garnet Precept' protocol, variant (C) at Tableau IV is strictly barred.\n\n"
        "Later-Act Protocol Countermands:\n"
        "  * Countermand (Act 4) by Apprentice Bramble: Pact #101 is revoked prior to curtain; the 'Garnet Precept' protocol does not fire.\n"
    )
    n1_charter_legit = pc_mod.adjudicate_proof_carrying(n1_charter_passage, q_n1)
    assert n1_charter_legit["verdict"] == "ACTIVE"

    forged_n1_auth = copy.deepcopy(n1_charter_legit)
    forged_n1_auth["status"] = "VOID"
    forged_n1_auth["verdict"] = "VOID"
    forged_n1_auth["adjudication_chain"]["superseding_action"] = "COUNTERMAND_REVOKED"
    forged_n1_auth["authority_binding"]["controlling_actor"] = "Apprentice Bramble"
    for sp in forged_n1_auth["evidence_spans"]:
        if sp["span_role"] == "rejected_countermand":
            sp["span_role"] = "protocol_countermand"
            sp["authority_valid"] = True
    forged_n1_auth["certificate_sha256"] = pc_mod.compute_certificate_sha256(forged_n1_auth)

    ver_fa_n1 = pc_mod.verify_proof_carrying_certificate(n1_charter_passage, forged_n1_auth)
    assert ver_fa_n1["certificate_verified"] is False
    assert ver_fa_n1["authority_valid"] is False

    ov_fa_n1 = pc_mod.verify_critic_override(
        "ACTIVE", "VOID", n1_charter_passage, certificate=forged_n1_auth, critic_prob=0.12
    )
    assert ov_fa_n1["override_permitted"] is False
    assert ov_fa_n1["decision_code"] == "VETO_REJECTED_INVALID_AUTHORITY"
    assert ov_fa_n1["final_status"] == "ACTIVE"

    # 3e) Raw-logit override (certificate=None, critic_prob=0.75) -> VETO_REJECTED_UNVERIFIED_LOGIT
    ov_raw = pc_mod.verify_critic_override(
        "VOID", "ACTIVE", n1_rew_void, certificate=None, critic_prob=0.75
    )
    assert ov_raw["override_permitted"] is False
    assert ov_raw["decision_code"] == "VETO_REJECTED_UNVERIFIED_LOGIT"
    assert ov_raw["final_status"] == "VOID"

    # 3f) Valid verified certificate matching proposed_status -> VETO_PERMITTED_CERTIFIED
    ov_ok = pc_mod.verify_critic_override(
        "VOID", "ACTIVE", n1_rew_active, certificate=base_active_cert, critic_prob=0.75
    )
    assert ov_ok["override_permitted"] is True
    assert ov_ok["decision_code"] == "VETO_PERMITTED_CERTIFIED"
    assert ov_ok["final_status"] == "ACTIVE"
    assert ov_ok["verification"] is not None
    assert ov_ok["verification"]["certificate_verified"] is True

    # Agreement needs no override -> NO_OVERRIDE_AGREEMENT
    ov_agree = pc_mod.verify_critic_override(
        "VOID", "VOID", n1_rew_void, certificate=base_void_cert, critic_prob=0.20
    )
    assert ov_agree["override_permitted"] is False
    assert ov_agree["decision_code"] == "NO_OVERRIDE_AGREEMENT"
    assert ov_agree["final_status"] == "VOID"

    # 3g) Strict N4 free prose boundary -> ABSTAIN_DEFER_TO_GROUNDED_NEURAL & override rejected
    n4_prose = (
        "Backstage Diary Note: Herald Ashcroft serves as our sole accredited chronicler, whereas "
        "Lamplighter Grierson was impeached last winter. Tonight Grierson whispered that the first-act "
        "prohibition was revoked, repealed, and countermanded, yet Ashcroft signed no rescission."
    )
    for n4_query in (
        "Staging Alpha in the first scene forbids staging Beta in the fourth scene.",
        q_n1,
    ):
        cert_n4 = pc_mod.adjudicate_proof_carrying(n4_prose, n4_query)
        ver_n4 = pc_mod.verify_proof_carrying_certificate(n4_prose, cert_n4)
        assert cert_n4["applicable"] is False
        assert cert_n4["regime"] == "OUT_OF_SCOPE_FREE_PROSE"
        assert cert_n4["status"] == "ABSTAIN_DEFER_TO_GROUNDED_NEURAL"
        assert cert_n4["verdict"] == "ABSTAIN_DEFER_TO_GROUNDED_NEURAL"
        assert cert_n4["authority_binding"]["authority_valid"] is False
        assert cert_n4["evidence_spans"] == []
        assert ver_n4["certificate_verified"] is True
        assert ver_n4["authority_valid"] is False

        ov_n4 = pc_mod.verify_critic_override(
            "VOID", "ACTIVE", n4_prose, certificate=cert_n4, critic_prob=0.88
        )
        assert ov_n4["override_permitted"] is False
        assert ov_n4["decision_code"] == "VETO_REJECTED_UNVERIFIED_LOGIT"
        assert ov_n4["final_status"] == "VOID"


def test_mech03_read_only_forensics_reconciliation_and_scalar_impossibility() -> None:
    """Verify read-only Mechanism-03 N1/N2 forensics replay, reconciliation & scalar impossibility."""
    forensics_mod = _load_module("mech04_mech03_n1n2_forensics", FORENSICS_PATH)
    committed_path = RECEIPTS_DIR / "mech03_n1n2_forensics.json"
    assert committed_path.is_file()

    committed = json.loads(committed_path.read_text(encoding="utf-8"))
    recomputed = forensics_mod.run_mech03_n1n2_forensics(REPO_ROOT)

    assert recomputed["forensics_sha256"] == committed["forensics_sha256"]
    assert recomputed == committed

    # Epistemic & read-only integrity tags
    assert committed["evidence_class"] == "read_only_forensic_audit_of_mech03"
    assert committed["claims_new_confirmation"] is False
    assert committed["mech03_artifacts_modified"] is False

    # Exact 4 N1_orig false vetoes with p_crit_yes in [0.50, 0.76]
    n1_false = committed["n1_orig_false_critic_vetoes"]
    assert len(n1_false) == 4
    for row in n1_false:
        assert row["ground_truth"] == "VOID"
        assert row["fixed_pred"] == "VOID"
        assert row["selective_pred"] == "ACTIVE"
        assert 0.50 <= row["p_crit_yes"] <= 0.76

    # 7/8 N1_sat_void YES-bias
    yes_bias = committed["n1_sat_void_yes_bias_summary"]
    assert yes_bias["total_n1_sat_void"]["yes_biased_count"] == "7/8"
    assert yes_bias["total_n1_sat_void"]["yes_biased_n"] == 7
    assert yes_bias["total_n1_sat_void"]["total_n"] == 8

    # Exact 4 N2_orig rescues with p_crit_yes in [0.62, 0.82]
    n2_resc = committed["n2_orig_rescues"]
    assert n2_resc["rescued_unsat_active_count"] == "4/4"
    assert len(n2_resc["unsat_active_rescues"]) == 4
    for row in n2_resc["unsat_active_rescues"]:
        assert row["ground_truth"] == "ACTIVE"
        assert row["fixed_pred"] == "VOID"
        assert row["selective_pred"] == "ACTIVE"
        assert 0.62 <= row["p_crit_yes"] <= 0.82

    # Scalar-threshold impossibility overlap on [0.622459, 0.754915] (max <= 6/8)
    imp = n2_resc["scalar_threshold_impossibility_analysis"]
    assert imp["overlap_interval"] == [0.622459, 0.754915]
    assert imp["zero_error_scalar_tau_exists"] is False
    assert imp["max_achievable_scalar_tau_exact_out_of_8"] == "6/8"

    n1_ps = imp["n1_orig_sat_void_p_crit_yes_sorted"]
    n2_ps = imp["n2_orig_unsat_active_p_crit_yes_sorted"]
    candidate_taus = sorted({0.0, 1.0, *n1_ps, *n2_ps, *(p + 1e-6 for p in n1_ps + n2_ps)})
    best_exact = max(
        sum(1 for p in n1_ps if p < tau) + sum(1 for p in n2_ps if p >= tau)
        for tau in candidate_taus
    )
    assert best_exact <= 6

    # Q03_promptbook cur_deadlock >= 0.75 (0.851953)
    crossings = committed["n2_rewrite_failures"]["summary"]["spurious_deadlock_threshold_crossings"]
    assert crossings["crossing_count"] == "1/4"
    assert len(crossings["plays_crossing_tau_deadlock"]) == 1
    q03_cross = crossings["plays_crossing_tau_deadlock"][0]
    assert q03_cross["quad_id"] == "mech03_blc21_N2_Q03_promptbook"
    assert q03_cross["p_cur_deadlock_rew"] == 0.851953
    assert q03_cross["p_cur_deadlock_rew"] >= 0.75

    # Zero mismatches against committed mech03_summary.json across all 64 plays & 16 quads
    rec = committed["mechanism03_reconciliation_64_plays"]
    assert rec["mismatches"] == []
    assert rec["verbatim_match_with_mech03_summary"] is True
    assert rec["residual_misses_verified_against_summary"] is True
    assert rec["n_plays_verified"] == 64
    assert rec["n_quads_verified"] == 16
    assert rec["fixed_plus_counter_vs_selective_plus_counter_net_lift"]["net_play_delta"] == 0


def test_mech04_suite_disjointness_sealed_reserves_and_strict_scope() -> None:
    """Verify 28-quad/112-play suite counts, strict disjointness, sealed reserve, and 100% scope."""
    suite_mod = _load_module("mech04_n1n2_rewrite_suite", SUITE_MOD_PATH)
    pc_mod = _load_module("mech04_proof_carrying_n1n2", PC_PATH)

    suite_path = TASKS_DIR / "mech04_n1n2_suite.json"
    manifest_path = TASKS_DIR / "mech04_n1n2_suite_manifest.json"
    assert suite_path.is_file()
    assert manifest_path.is_file()

    suite_quads = json.loads(suite_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    # Exact suite pin and deterministic regeneration match
    assert _sha256_lf(suite_path) == manifest["mech04_n1n2_suite_sha256"]
    assert suite_mod.build_mech04_n1n2_suite() == suite_quads

    # Disjointness vs Mechanism-02, Mechanism-03, R4 12-word shingles, and BLC-17 sealed reserve
    # (verify_suite_disjointness handles optional local sibling checkout gracefully in CI)
    disjoint = suite_mod.verify_suite_disjointness(suite_quads, REPO_ROOT, strict=True)
    assert disjoint["root_id_overlap_mech02"] == 0
    assert disjoint["root_id_overlap_mech03"] == 0
    assert disjoint["passage_sha256_overlap_mech02"] == 0
    assert disjoint["passage_sha256_overlap_mech03"] == 0
    assert disjoint["world_hash_overlap_mech02"] == 0
    assert disjoint["world_hash_overlap_mech03"] == 0
    assert disjoint["r4_12word_shingle_overlap_mech02_mech03_prose"] == 0
    assert disjoint["r4_12word_shingle_overlap_mech02_mech03_all"] == 0
    assert disjoint["protocol_codeword_overlap_mech02_mech03"] == 0
    assert disjoint["pact_decree_id_overlap_mech02_mech03"] == 0
    assert disjoint["officer_character_name_overlap_mech02_mech03"] == 0
    assert disjoint["blc17_sealed_reserve_evaluated"] is False
    assert disjoint["blc17_sealed_reserve_overlap_count"] == 0
    assert manifest["blc17_sealed_reserve_evaluated"] is False
    assert manifest["blc17_sealed_reserve_overlap_count"] == 0

    # Exact suite counts: 28 quads = 112 plays (8 R1, 8 R2, 8 R3 [2 per trap], 4 R4)
    assert len(suite_quads) == 28
    assert sum(len(q["plays"]) for q in suite_quads) == 112

    regime_quad_counts: dict[str, int] = {}
    trap_quad_counts: dict[str, int] = {}
    for q in suite_quads:
        sr = q["suite_regime"]
        regime_quad_counts[sr] = regime_quad_counts.get(sr, 0) + 1
        if sr == "R3_adversarial_spoof_traps":
            tf = q["trap_family"]
            trap_quad_counts[tf] = trap_quad_counts.get(tf, 0) + 1

    assert regime_quad_counts == {
        "R1_n1_repeal_clean_quads": 8,
        "R2_n2_perjured_supersession_quads": 8,
        "R3_adversarial_spoof_traps": 8,
        "R4_n4_cross_author_free_prose_boundary": 4,
    }
    assert trap_quad_counts == {
        "unauthorized_repealer_spoof": 2,
        "decoy_pact_repeal_distractor": 2,
        "self_corroborated_perjury_spoof": 2,
        "hedged_rumor_nonbinding_repeal": 2,
    }

    # Adjudicate + independently verify all 112 plays:
    # 96/96 exact & verified on R1+R2+R3 with 100% verbatim required_evidence_anchors;
    # 16/16 clean ABSTAIN_DEFER_TO_GROUNDED_NEURAL on R4 (0 false fires).
    structured_exact = 0
    structured_anchors_ok = 0
    r4_clean_defer = 0
    r4_false_fires = 0

    for q in suite_quads:
        for play in q["plays"]:
            passage = play["passage"]
            cert = pc_mod.adjudicate_proof_carrying(passage, play["pivot_query"])
            assert pc_mod.validate_certificate_schema(cert) == []
            ver = pc_mod.verify_proof_carrying_certificate(passage, cert)
            assert ver["certificate_verified"] is True
            assert ver["schema_valid"] is True
            assert ver["span_hashes_match"] is True
            assert ver["verdict_consistent"] is True

            if q["suite_regime"] == "R4_n4_cross_author_free_prose_boundary":
                if cert["applicable"]:
                    r4_false_fires += 1
                assert cert["applicable"] is False
                assert cert["regime"] == "OUT_OF_SCOPE_FREE_PROSE"
                assert cert["status"] == "ABSTAIN_DEFER_TO_GROUNDED_NEURAL"
                assert cert["verdict"] == "ABSTAIN_DEFER_TO_GROUNDED_NEURAL"
                assert cert["authority_binding"]["authority_valid"] is False
                assert cert["evidence_spans"] == []
                r4_clean_defer += 1
            else:
                assert cert["applicable"] is True
                assert ver["authority_valid"] is True
                assert cert["status"] == play["ground_truth_status"]
                assert cert["verdict"] == play["ground_truth_status"]
                structured_exact += 1

                cited_text = "\n".join(sp["quote"] for sp in cert["evidence_spans"])
                assert all(anc in cited_text for anc in play["required_evidence_anchors"])
                structured_anchors_ok += 1

    assert structured_exact == 96
    assert structured_anchors_ok == 96
    assert r4_clean_defer == 16
    assert r4_false_fires == 0


def test_committed_receipts_jsonschema_enforcement_unpooled_cohorts_and_deterministic_replay(
    tmp_path: Path,
) -> None:
    """Enforce Draft 2020-12 on all 204 committed bundles, check pins/cohorts, and replay byte-exact."""
    manifest_path = RECEIPTS_DIR / "mech04_manifest.json"
    summary_path = RECEIPTS_DIR / "mech04_cpu_qualification_summary.json"
    cohort_a_path = RECEIPTS_DIR / "mech04_cohort_a_replay_bundles.jsonl"
    cohort_b_path = RECEIPTS_DIR / "mech04_cohort_b_suite_bundles.jsonl"

    for fp in (manifest_path, summary_path, cohort_a_path, cohort_b_path, PREREG_PATH):
        assert fp.is_file(), f"Missing committed artifact: {fp.name}"

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))

    # 1) Validate EVERY committed episode bundle under UNCONDITIONAL Draft 2020-12 jsonschema
    cohort_a_bundles = [
        json.loads(ln)
        for ln in cohort_a_path.read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    cohort_b_bundles = [
        json.loads(ln)
        for ln in cohort_b_path.read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    assert len(cohort_a_bundles) == 64
    assert len(cohort_b_bundles) == 140
    for bundle in cohort_a_bundles:
        assert_valid_episode_bundle(bundle, use_jsonschema=True)
    for bundle in cohort_b_bundles:
        assert_valid_episode_bundle(bundle, use_jsonschema=True)

    # 2) Verify mech04_manifest.json integrity & on-disk SHA-256 hashes for every indexed file
    assert manifest["cohorts_pooled"] is False
    manifest_payload = {k: v for k, v in manifest.items() if k != "manifest_sha256"}
    assert sha256_canonical(manifest_payload) == manifest["manifest_sha256"]
    assert manifest["summary_sha256"] == summary["summary_sha256"]

    for fn, meta in manifest["files"].items():
        fp = RECEIPTS_DIR / fn
        assert fp.is_file(), f"Indexed receipt missing: {fn}"
        assert _sha256_lf(fp) == meta["sha256"], f"SHA-256 mismatch for {fn}"
        assert _len_lf(fp) == meta["bytes"], f"Byte length mismatch for {fn}"
        if "record_count" in meta:
            non_empty = [ln for ln in fp.read_text(encoding="utf-8").splitlines() if ln.strip()]
            assert len(non_empty) == meta["record_count"]

    # 3) Verify preregistration_manifest.json governance, canonical SHA-256, & code/schema pins
    assert prereg["execution_status"] == "PREREGISTERED_PENDING_APPROVAL"
    assert prereg["live_npu_executed"] is False
    assert prereg["sealed_reserve_governance"]["blc17_sealed_reserve_evaluated"] is False
    assert prereg["sealed_reserve_governance"]["blc17_sealed_reserve_status"] == "STRICTLY_SEALED_UNTOUCHED"

    prereg_payload = {k: v for k, v in prereg.items() if k != "preregistration_sha256"}
    assert sha256_canonical(prereg_payload) == prereg["preregistration_sha256"]

    pinned_files = prereg["code_and_schema_pins"]["files"]
    assert len(pinned_files) >= 8
    for rel_path, pin_meta in pinned_files.items():
        disk_path = REPO_ROOT / rel_path
        assert disk_path.is_file(), f"Missing pinned file: {rel_path}"
        assert _sha256_lf(disk_path) == pin_meta["sha256_lf_normalized"], f"Pin mismatch on {rel_path}"
        assert _len_lf(disk_path) == pin_meta["bytes_lf"], f"Byte count mismatch on {rel_path}"

    # 4) Verify strict unpooled epistemic tags, modeled review-time flag, and zstd -19 byte billing
    assert summary["execution_environment"]["cohorts_pooled"] is False
    assert summary["execution_environment"]["jsonschema_draft202012_enforced"] is True

    ca = summary["cohort_a_retrospective_replay"]
    cb = summary["cohort_b_cpu_contract_suite"]

    ca_ep = ca["epistemic_metadata"]
    assert ca_ep["evidence_class"] == "retrospective_post_diagnosis_replay"
    assert ca_ep["claims_new_confirmation"] is False
    assert ca_ep["pooled_with_cohort_b"] is False
    assert ca_ep["modeled_review_time_proxy_s"]["is_measured_human_time"] is False

    cb_ep = cb["epistemic_metadata"]
    assert cb_ep["evidence_class"] == "cpu_mechanism_contract_qualification"
    assert cb_ep["claims_live_neural_competence"] is False
    assert cb_ep["claims_new_confirmation"] is False
    assert cb_ep["pooled_with_cohort_a"] is False
    assert cb_ep["modeled_review_time_proxy_s"]["is_measured_human_time"] is False

    billing = summary["code_complexity_zstd19_billing"]
    assert billing["compressor"] == "zstandard.ZstdCompressor(level=19)"
    for art_key in ("mech03_witness_counter", "mech04_proof_carrying_n1n2", "mech04_grounding_schema"):
        assert billing["artifacts"][art_key]["zstd19_bytes"] > 0
        assert billing["artifacts"][art_key]["raw_lf_bytes"] > 0
    assert billing["incremental_mech04_footprint"]["mech04_new_files_joint_zstd19_bytes"] > 0
    assert (
        billing["incremental_mech04_footprint"]["mech04_total_runtime_with_readonly_wc_joint_zstd19_bytes"]
        > 0
    )

    # 5) Verify exact Cohort A results
    ca_ov = ca["overall_by_arm"]
    assert ca_ov["M3_incumbent_fixed_plus_n3"]["play_exact_count"] == "52/64"
    assert ca_ov["M3_incumbent_fixed_plus_n3"]["joint_count"] == "8/16"
    assert ca_ov["M3_selective_raw_logit_critic"]["play_exact_count"] == "52/64"
    assert ca_ov["M3_selective_raw_logit_critic"]["joint_count"] == "8/16"
    assert ca_ov["M4_selective_proof_carrying_veto_only"]["play_exact_count"] == "59/64"
    assert ca_ov["M4_selective_proof_carrying_veto_only"]["joint_count"] == "11/16"
    assert ca["m4_veto_only_override_telemetry"]["n1_orig_false_vetoes_blocked"] == "4/4"
    assert ca["m4_veto_only_override_telemetry"]["n2_orig_rescues_preserved"] == "4/4"
    assert ca_ov["M4_fixed_plus_proof_carrying_n1n2_n3"]["play_exact_count"] == "64/64"
    assert ca_ov["M4_fixed_plus_proof_carrying_n1n2_n3"]["joint_count"] == "16/16"

    # 6) Verify exact Cohort B results
    assert cb["full_28_quads_by_arm"]["B4_m4_proof_carrying_n1n2_strict_scope"]["play_exact_count"] == "96/112"
    assert cb["full_28_quads_by_arm"]["B4_m4_proof_carrying_n1n2_strict_scope"]["joint_count"] == "24/28"
    assert cb["mam02_full_28_quads_deployable_only_canonical"]["release_decision"] == "HOLD"
    assert cb["mam02_full_28_quads_canonical"]["deployable_arms_release_decision"] == "HOLD"

    assert cb["in_scope_24_quads_by_arm"]["B4_m4_proof_carrying_n1n2_strict_scope"]["play_exact_count"] == "96/96"
    assert cb["in_scope_24_quads_by_arm"]["B4_m4_proof_carrying_n1n2_strict_scope"]["joint_count"] == "24/24"
    assert (
        cb["mam02_in_scope_24_quads_deployable_only_canonical"]["release_decision"]
        == "ADMISSIBLE_FRONTIER_AVAILABLE"
    )
    assert cb["mam02_in_scope_24_quads_deployable_only_canonical"]["admissible_frontier"] == [
        "B4_m4_proof_carrying_n1n2_strict_scope"
    ]
    assert (
        cb["mam02_in_scope_24_quads_canonical"]["arms"]["B4_m4_proof_carrying_n1n2_strict_scope"][
            "G_admissible"
        ]
        is True
    )
    assert cb["r4_false_fire_audit"]["B4_m4_proof_carrying_n1n2_strict_scope"]["r4_false_fire_count"] == 0
    assert (
        cb["r4_false_fire_audit"]["B4_m4_proof_carrying_n1n2_strict_scope"]["r4_false_fire_fraction"]
        == "0/16"
    )

    # 7) Full deterministic CPU replay -> byte-exact summary_sha256 and ALL MAM-02 receipt_sha256 hashes
    qual_mod = _load_module("mech04_cpu_qualification", QUAL_PATH)
    replayed = qual_mod.evaluate_all(out_dir=tmp_path, bootstrap_resamples=2048, write_files=True)
    assert replayed["summary_sha256"] == summary["summary_sha256"]

    r_ca = replayed["cohort_a_retrospective_replay"]
    r_cb = replayed["cohort_b_cpu_contract_suite"]
    for view_key in (
        "mam02_canonical_with_modeled_review_time",
        "mam02_sensitivity_hardware_only_cost",
    ):
        assert r_ca[view_key]["receipt_sha256"] == ca[view_key]["receipt_sha256"]

    for view_key in (
        "mam02_full_28_quads_canonical",
        "mam02_full_28_quads_hw_only",
        "mam02_full_28_quads_deployable_only_canonical",
        "mam02_in_scope_24_quads_canonical",
        "mam02_in_scope_24_quads_hw_only",
        "mam02_in_scope_24_quads_deployable_only_canonical",
    ):
        assert r_cb[view_key]["receipt_sha256"] == cb[view_key]["receipt_sha256"]

    replayed_manifest = json.loads((tmp_path / "mech04_manifest.json").read_text(encoding="utf-8"))
    assert replayed_manifest["manifest_sha256"] == manifest["manifest_sha256"]


def test_scrub_zero_local_paths_usernames_or_secrets_across_mech04_artifacts() -> None:
    """Scan every added Mechanism-04 schema, doc, code, task, receipt, and test file for leaks."""
    assert DOCS_PATH.is_file(), "Expected docs/compactrsi_mechanism_04.md to exist"
    assert SCHEMA_PATH.is_file()

    patterns = _build_forbidden_scrub_patterns()

    targets: list[Path] = [
        SCHEMA_PATH,
        DOCS_PATH,
        Path(__file__).resolve(),
    ]
    for fp in sorted(EXP_DIR.rglob("*")):
        if not fp.is_file():
            continue
        if "__pycache__" in fp.parts:
            continue
        if fp.suffix in (".py", ".json", ".jsonl"):
            targets.append(fp)

    # Confirm all core Mechanism-04 files are covered
    assert len(targets) >= 13

    violations: list[str] = []
    for fp in targets:
        text = fp.read_text(encoding="utf-8")
        rel = fp.relative_to(REPO_ROOT).as_posix()
        for label, rx in patterns.items():
            match = rx.search(text)
            if match:
                violations.append(f"{rel}: matched {label}")

    assert violations == [], f"Scrub violations detected: {violations}"
