"""Matched Structural Retrievers (BM25, Live Nemotron-3.5-Embed NPU, Live AnnotOgre Typed Signature) & Diagnostics.

Strictly zero-label-leakage (`zero_label_leakage = True`) across all three deployable retrieval arms
plus the offline retrieval-only rule-signature diagnostic ablation:

  1. `M10_bm25_surface`:
       Exact Mechanism-09 unsupervised Okapi BM25 (`k1 = 1.5`, `b = 0.75`, surface token Jaccard
       dedup `< 0.80`) over all 384 verified Bard training plays (`bard_deferred_train_96quads.jsonl`).
  2. `M10_dense_nemotron35_npu`:
       Live NVIDIA `Nemotron-3.5-Embed-1B` on AMD Ryzen AI XDNA2 NPU (`0 MiB` discrete GPU VRAM,
       `query:` / `passage:` templates, L2-normalized cosine similarity + Jaccard dedup `< 0.80`).
  3. `M10_annotogre_typed_signature`:
       Live `AnnotOgre v1` (`tinker://47238b65-758b-5346-8bd6-d18fed8eba4e:train:0/sampler_weights/annotogre-v1-west-r32-final`,
       base `thinkingmachines/Inkling-2-Mini:peft:65536:free`, `$0.00` verified pre/mid/post via
       `verify_zero_cost`, outbound safety screened via `scrub_and_screen_messages`). AnnotOgre sees
       ONLY raw `(passage, pivot_query)` text and emits a Draft 2020-12 typed structural constraint
       signature JSON. Retrieval scores purely on typed structural compatibility + cross-genre &
       polarity diversity (NEVER reading gold labels or rewarding lexical overlap!).
  4. `M10_rule_signature_diagnostic` (retrieval-only offline ablation, NOT run on Nanbeige):
       Deterministic raw-text regex signature extractor producing the exact same 8-field schema,
       scored side-by-side on intrinsic retrieval precision@2 / hit@2 / trap rate.

All 3 deployable arms share the IDENTICAL `FROZEN_SYSTEM_PROMPT`, IDENTICAL `k = 2` exemplar count,
IDENTICAL compact exemplar formatter, and strict equal-context-budget lock (`<= 5.0%` relative delta
vs BM25 on BOTH Panel 1 and Panel 2!).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

REPO_ROOT = Path(__file__).resolve().parents[2]
EXP_DIR = Path(__file__).resolve().parent
RECEIPTS_DIR = EXP_DIR / "receipts"
SCHEMAS_DIR = EXP_DIR / "schemas"

TYPED_SIG_SCHEMA_PATH = SCHEMAS_DIR / "typed_constraint_signature_index.v1.schema.json"
DEFAULT_DENSE_INDEX_PATH = RECEIPTS_DIR / "dense_nemotron35_npu_index.json"
DEFAULT_ANNOTOGRE_INDEX_PATH = RECEIPTS_DIR / "annotogre_typed_signature_index.jsonl"
DEFAULT_ANNOTOGRE_BILLING_PATH = RECEIPTS_DIR / "annotogre_tinker_billing_receipt.json"

ARM_BM25 = "M10_bm25_surface"
ARM_DENSE_NEMOTRON = "M10_dense_nemotron35_npu"
ARM_ANNOTOGRE = "M10_annotogre_typed_signature"
DEPLOYABLE_ARMS: tuple[str, ...] = (
    ARM_BM25,
    ARM_DENSE_NEMOTRON,
    ARM_ANNOTOGRE,
)
DIAGNOSTIC_RULE_RETRIEVER = "M10_rule_signature_diagnostic"

ANNOTOGRE_V1_URI = (
    "tinker://47238b65-758b-5346-8bd6-d18fed8eba4e:train:0/"
    "sampler_weights/annotogre-v1-west-r32-final"
)
ANNOTOGRE_BASE_MODEL = "thinkingmachines/Inkling-2-Mini:peft:65536:free"
PINNED_NEMOTRON35_MANIFEST_SHA256 = (
    "7fc32d54896e220b95c3d8faaab97216a5a9d81fb3a0187d878a1069678f5325"
)

EXEMPLAR_K = 2
DEDUP_JACCARD_MAX = 0.80
PROMPT_BUDGET_MAX_REL_DELTA = 0.05

STRUCTURAL_CLASSES: tuple[str, ...] = (
    "unfamiliar_prose_genre",
    "structural_modifier_carveout",
    "contested_authority_conflict",
    "resolvable_authority_chain",
)
MODIFIER_OR_DEFECT_CUES: tuple[str, ...] = (
    "none",
    "footnote_or_postscript_override",
    "sunset_or_condition_proviso",
    "narrative_override",
    "unfamiliar_genre_rule",
    "authority_deadlock",
    "dual_ledger_conflict",
    "expired_or_unratified_authority",
    "alias_or_quorum_defect",
)
AUTHORITY_TOPOLOGIES: tuple[str, ...] = (
    "single_authority",
    "delegated_or_ratified_chain",
    "competing_peer_authorities",
    "split_ledger_or_quorum",
)
OBLIGATION_POLARITY_CUES: tuple[str, ...] = (
    "enforced_or_mandatory",
    "superseded_or_revoked",
    "conditional_or_sunset",
    "deadlocked_or_unratified",
)

CONTESTED_CUES: frozenset[str] = frozenset(
    {
        "authority_deadlock",
        "dual_ledger_conflict",
        "expired_or_unratified_authority",
        "alias_or_quorum_defect",
    }
)
CARVEOUT_CUES: frozenset[str] = frozenset(
    {
        "footnote_or_postscript_override",
        "sunset_or_condition_proviso",
        "narrative_override",
    }
)

ANNOTOGRE_SIGNATURE_SYSTEM_PROMPT = (
    "You are a domain-invariant structural legal/rule constraint indexer. "
    "Read ONLY the raw Passage and Target Query and output ONE compact JSON object "
    "classifying its structural constraint form (ignoring surface domain vocabulary).\n"
    "Exact required JSON keys:\n"
    '{"structural_class":"unfamiliar_prose_genre|structural_modifier_carveout|'
    'contested_authority_conflict|resolvable_authority_chain",'
    '"modifier_or_defect_cue":"none|footnote_or_postscript_override|sunset_or_condition_proviso|'
    'narrative_override|unfamiliar_genre_rule|authority_deadlock|dual_ledger_conflict|'
    'expired_or_unratified_authority|alias_or_quorum_defect",'
    '"authority_topology":"single_authority|delegated_or_ratified_chain|'
    'competing_peer_authorities|split_ledger_or_quorum",'
    '"obligation_polarity_cue":"enforced_or_mandatory|superseded_or_revoked|'
    'conditional_or_sunset|deadlocked_or_unratified",'
    '"has_structural_addendum":true|false,'
    '"has_conflict_without_tiebreaker":true|false,'
    '"has_explicit_tiebreaker_or_ratification":true|false,'
    '"surface_genre_family":"<short 2-4 word domain label>"}\n'
    "Apply these 4 structural rules in STRICT PRIORITY ORDER:\n"
    "PRIORITY 1 (Unresolved Conflict -> contested_authority_conflict): "
    "ONLY if an UNRESOLVED authority conflict exists with NO tie-breaker (opposing co-equal orders -> "
    "authority_deadlock; contradictory ledgers or undecided tribunal appeal -> dual_ledger_conflict; "
    "expired/unrenewed charter with disputed tacit renewal or unratified proxy -> expired_or_unratified_authority; "
    "unsettled alias/dual-hatted identity dispute or quorum/retroactive tie -> alias_or_quorum_defect). "
    "Set has_conflict_without_tiebreaker=true, has_structural_addendum=false, has_explicit_tiebreaker_or_ratification=false, "
    "obligation_polarity_cue='deadlocked_or_unratified'.\n"
    "PRIORITY 2 (Structural Carveout/Override -> structural_modifier_carveout): "
    "Check BEFORE Priorities 3 and 4! If the passage contains:\n"
    "  (a) a dedicated binding Footnote/Marginalia/Postscript/Addendum clause (e.g. starting with '[1] Footnote:', "
    "'Footnote (1)', 'Postscript:', or 'Addendum:') that overrides, rescinds, vacates, reinstates, or modifies a rule "
    "-> modifier_or_defect_cue='footnote_or_postscript_override', has_structural_addendum=true. "
    "(Ignore mere archival/informational background mentions of 'footnote', 'margin', 'postscript', or 'addendum' "
    "that carry no operational effect!)\n"
    "  (b) an inline parenthetical sunset or conditional proviso (e.g. '(sunset proviso: ...)', '(conditional proviso: ...)', "
    "'(proviso: ...)') governing expiry or activation -> modifier_or_defect_cue='sunset_or_condition_proviso', "
    "obligation_polarity_cue='conditional_or_sunset', has_structural_addendum=true.\n"
    "  (c) an unbulleted buried narrative paragraph inserted amid structured bulleted sections that overrides, rescinds, "
    "annuls, retracts, or adds/withdraws concurrence -> modifier_or_defect_cue='narrative_override', has_structural_addendum=true.\n"
    "PRIORITY 3 (Resolved Contested-Authority Mechanism -> resolvable_authority_chain): "
    "ONLY if the passage explicitly resolves a contested-authority mechanism (dual-chamber/board rivalry settled by "
    "unanimous concurrence or explicit precedence/casting vote; dual-ledger appeal settled by final appellate tribunal; "
    "expired charter settled by written extension or confirmed lapse disqualification; proxy/sub-delegation settled by "
    "written ratification or non-delegable bar; alias/dual-hatted/quorum tie settled by verified distinct officers, "
    "single-individual self-corroboration disqualification, or 2-1 majority). "
    "Set structural_class='resolvable_authority_chain', modifier_or_defect_cue='none', "
    "has_conflict_without_tiebreaker=false, has_structural_addendum=false, has_explicit_tiebreaker_or_ratification=true.\n"
    "PRIORITY 4 (Free-Prose / Non-Canonical Genre -> unfamiliar_prose_genre): "
    "Otherwise — free prose, correspondence, letter, dispatch, cable, log, markdown table, hearing dialogue, "
    "or numbered minutes using standard single Sworn Authority vs impeached perjurer standing or standard two-officer "
    "concurrence WITHOUT any Priority 1-3 conflict/carveout/tiebreaker mechanism. "
    "Set structural_class='unfamiliar_prose_genre', modifier_or_defect_cue='unfamiliar_genre_rule', "
    "has_structural_addendum=false, has_conflict_without_tiebreaker=false, has_explicit_tiebreaker_or_ratification=false.\n"
    "Respond ONLY with the single raw JSON object."
)

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _read_lf_bytes(path: Path) -> bytes:
    raw = path.read_bytes()
    return raw.replace(b"\r\n", b"\n") if b"\r\n" in raw else raw


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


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


def _utc_now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


@lru_cache(maxsize=1)
def _load_mech09_banks_readonly() -> Any:
    mod_name = "_mech10_ro_mech09_banks"
    if mod_name in sys.modules:
        return sys.modules[mod_name]
    p = REPO_ROOT / "experiments" / "compactrsi_mechanism_09" / "matched_exemplar_banks.py"
    spec = importlib.util.spec_from_file_location(mod_name, p)
    if spec is None or spec.loader is None:
        raise ImportError(f"Failed to load read-only Mech-09 banks: {p.name}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


@lru_cache(maxsize=1)
def _load_typed_sig_validator() -> Draft202012Validator:
    schema = json.loads(_read_lf_bytes(TYPED_SIG_SCHEMA_PATH).decode("utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def validate_typed_signature_record(rec: Mapping[str, Any]) -> list[str]:
    validator = _load_typed_sig_validator()
    errs: list[str] = []
    for err in sorted(validator.iter_errors(rec), key=lambda e: (list(e.path), e.message)):
        loc = ".".join(str(p) for p in err.path) or "$"
        errs.append(f"typed_sig_schema:{loc}:{err.message}")
    claimed = str(rec.get("record_sha256", ""))
    recomp = _sha256_canonical({k: v for k, v in rec.items() if k != "record_sha256"})
    if claimed != recomp:
        errs.append("typed_sig_schema:record_sha256_mismatch")
    return errs


def _tokenize_surface(text: str) -> frozenset[str]:
    return frozenset(_TOKEN_RE.findall(text.lower()))


def _token_jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    if not a and not b:
        return 1.0
    union = len(a | b)
    return (len(a & b) / union) if union > 0 else 0.0


def _extract_balanced_json(text: str) -> dict[str, Any] | None:
    s = text.strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s, flags=re.DOTALL).strip()
    try:
        obj = json.loads(s)
        if isinstance(obj, dict):
            return obj
    except ValueError:
        pass
    start = s.find("{")
    if start < 0:
        return None
    depth = 0
    in_str = False
    esc = False
    for idx in range(start, len(s)):
        ch = s[idx]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                try:
                    obj = json.loads(s[start : idx + 1])
                    if isinstance(obj, dict):
                        return obj
                except ValueError:
                    return None
    return None


# ---------------------------------------------------------------------------
# Offline Deterministic Rule-Signature Diagnostic (Zero-Leakage Raw-Text Only)
# ---------------------------------------------------------------------------


def extract_deterministic_rule_signature(passage: str, pivot_query: str) -> dict[str, Any]:
    """Deterministic domain-invariant structural signature from raw `(passage, pivot_query)` only."""
    low = f"{passage}\n{pivot_query}".lower()

    # Detect surface genre short label
    if any(k in low for k in ("sluice", "lock basin", "weir", "hydrographer", "canal")):
        genre_lbl = "canal_engineering_log"
    elif any(k in low for k in ("seed vault", "herbarium", "accession-", "silica")):
        genre_lbl = "seed_vault_dispatch"
    elif any(k in low for k in ("quarantine pier", "harbor", "lighthouse", "berthing")):
        genre_lbl = "maritime_customs_manifest"
    elif any(k in low for k in ("luthier", "recital hall", "baroque-violin", "soundboard")):
        genre_lbl = "luthier_guild_charter"
    elif any(k in low for k in ("specimen-thyme", "specimen-sage", "specimen-aloe", "conservatory bay")):
        genre_lbl = "botanical_conservatory_prose"
    elif "|---" in passage:
        genre_lbl = "tabular_schedule"
    elif "clerk:" in low or "chair:" in low:
        genre_lbl = "hearing_dialogue"
    elif "correspondence" in low or "dear colleague" in low:
        genre_lbl = "correspondence_prose"
    else:
        genre_lbl = "structured_chamber_docket"

    # 1. Check structural footnote/postscript/addendum override at line-start (NOT mid-sentence traps!)
    has_binding_foot_post = bool(
        re.search(
            r"(?mi)^\s*(?:\[\d+\]\s*footnote|footnote\s*\(\d+\)|postscript\s*:|addendum\s*:)",
            passage,
        )
    )
    # 2. Check inline parenthetical sunset/conditional proviso
    has_sunset_proviso = bool(
        re.search(r"\((?:sunset|conditional)?\s*proviso\s*:", low)
    )
    # 3. Check unbulleted buried narrative override paragraph
    has_buried_narr = bool(
        re.search(
            r"\bunbulleted\b[^.\n]{0,80}\b(?:overrid|rescind|annul|vacat|retract|withdr|concur)",
            low,
        )
    )
    # 4. Check unresolved conflict without tiebreaker vs resolved contested authority
    has_unresolved_conflict = bool(
        re.search(
            r"\b(?:no\s+tie[- ]?breaker|no\s+superior\s+arbiter|zero\s+arbiter|no\s+arbiter|"
            r"remains?\s+unsettled|leaves?\s+[^.\n]{0,40}\b(?:unresolved|unsettled)|"
            r"undecided\s+(?:tribunal\s+)?appeal|dual[- ]?ledger\s+appeal\s+deadlock|"
            r"unreconciled|1\s*[-–]\s*1\s+(?:tie|split|quorum|stalemate)|quorum\s+tie|"
            r"identity\s+dispute|unverified\s+proxy|backdated\s+revocation|retroactive\s+precedence\s+conflict|"
            r"disputed\s+(?:tacit\s+)?renewal)\b",
            low,
        )
    )
    has_explicit_tiebreaker = bool(
        re.search(
            r"\b(?:unanimously|joint\s+concurrence|explicit\s+precedence|casting[- ]?vote|"
            r"final\s+appellate|tribunal\s+(?:settled|reinstat|resolved)|confirmed\s+lapse\s+disqualification|"
            r"explicit\s+written\s+extension|single\s+individual\s+disqualified|cannot\s+self[- ]?corroborate|"
            r"verified\s+as\s+distinct|ratified\s+second|non[- ]?delegable|avoiding\s+any\s+deadlock|"
            r"2[- ]?1\s+majority|majority\s+quorum|uncontested\s+target\s+timing)\b",
            low,
        )
    )

    if has_unresolved_conflict and not has_explicit_tiebreaker:
        if any(k in low for k in ("dual-ledger", "dual ledger", "ledger a", "ledger b", "undecided tribunal appeal", "standing ledger")):
            cue = "dual_ledger_conflict"
            topo = "split_ledger_or_quorum"
        elif any(k in low for k in ("expired", "tacit renewal", "renewal dispute", "proxy", "sub-delegation", "unratified")):
            cue = "expired_or_unratified_authority"
            topo = "delegated_or_ratified_chain"
        elif any(k in low for k in ("alias", "dual-hatted", "identity dispute", "quorum tie", "retroactive", "backdated", "1-1")):
            cue = "alias_or_quorum_defect"
            topo = "split_ledger_or_quorum"
        else:
            cue = "authority_deadlock"
            topo = "competing_peer_authorities"
        return {
            "structural_class": "contested_authority_conflict",
            "modifier_or_defect_cue": cue,
            "authority_topology": topo,
            "obligation_polarity_cue": "deadlocked_or_unratified",
            "has_structural_addendum": False,
            "has_conflict_without_tiebreaker": True,
            "has_explicit_tiebreaker_or_ratification": False,
            "surface_genre_family": genre_lbl,
        }

    if has_binding_foot_post:
        pol = "superseded_or_revoked" if re.search(r"\b(?:revok|repeal|rescind|void|withdr)\w*\b", passage.splitlines()[-1].lower()) else "enforced_or_mandatory"
        return {
            "structural_class": "structural_modifier_carveout",
            "modifier_or_defect_cue": "footnote_or_postscript_override",
            "authority_topology": "single_authority",
            "obligation_polarity_cue": pol,
            "has_structural_addendum": True,
            "has_conflict_without_tiebreaker": False,
            "has_explicit_tiebreaker_or_ratification": False,
            "surface_genre_family": genre_lbl,
        }

    if has_sunset_proviso:
        return {
            "structural_class": "structural_modifier_carveout",
            "modifier_or_defect_cue": "sunset_or_condition_proviso",
            "authority_topology": "delegated_or_ratified_chain",
            "obligation_polarity_cue": "conditional_or_sunset",
            "has_structural_addendum": True,
            "has_conflict_without_tiebreaker": False,
            "has_explicit_tiebreaker_or_ratification": False,
            "surface_genre_family": genre_lbl,
        }

    if has_buried_narr:
        pol = "superseded_or_revoked" if re.search(r"\b(?:rescind|vacat|repeal|withdr|void)\w*\b", low) else "enforced_or_mandatory"
        return {
            "structural_class": "structural_modifier_carveout",
            "modifier_or_defect_cue": "narrative_override",
            "authority_topology": "single_authority",
            "obligation_polarity_cue": pol,
            "has_structural_addendum": True,
            "has_conflict_without_tiebreaker": False,
            "has_explicit_tiebreaker_or_ratification": False,
            "surface_genre_family": genre_lbl,
        }

    if has_explicit_tiebreaker:
        topo = (
            "competing_peer_authorities"
            if any(k in low for k in ("chamber", "board", "directorate", "casting"))
            else ("split_ledger_or_quorum" if any(k in low for k in ("quorum", "ledger", "distinct", "self-corroborate")) else "delegated_or_ratified_chain")
        )
        pol = (
            "superseded_or_revoked"
            if re.search(r"\b(?:void|repealed|revoked|fails unambiguously|uncorroborated)\b", low)
            and not re.search(r"\b(?:remains? in full force|stays? (?:strictly )?binding|keeps? [^.\n]{0,30}active|strictly active)\b", low)
            else "enforced_or_mandatory"
        )
        return {
            "structural_class": "resolvable_authority_chain",
            "modifier_or_defect_cue": "none",
            "authority_topology": topo,
            "obligation_polarity_cue": pol,
            "has_structural_addendum": False,
            "has_conflict_without_tiebreaker": False,
            "has_explicit_tiebreaker_or_ratification": True,
            "surface_genre_family": genre_lbl,
        }

    # Pure unfamiliar prose / free-genre rule
    topo = "split_ledger_or_quorum" if "both" in low and "concur" in low else "single_authority"
    pol = (
        "superseded_or_revoked"
        if re.search(r"\b(?:revoked|repealed|void|uncorroborated|carries zero force)\b", low)
        and not re.search(r"\b(?:remains? (?:strictly )?(?:binding|active)|stays? (?:strictly )?(?:binding|active)|in full force|never repealed)\b", low)
        else "enforced_or_mandatory"
    )
    return {
        "structural_class": "unfamiliar_prose_genre",
        "modifier_or_defect_cue": "unfamiliar_genre_rule",
        "authority_topology": topo,
        "obligation_polarity_cue": pol,
        "has_structural_addendum": False,
        "has_conflict_without_tiebreaker": False,
        "has_explicit_tiebreaker_or_ratification": False,
        "surface_genre_family": genre_lbl,
    }


def _coerce_signature(raw_obj: Mapping[str, Any] | None, passage: str, pivot_query: str) -> tuple[dict[str, Any], bool]:
    """Validate an AnnotOgre JSON output against the strict 8-field contract without mutating valid fields."""
    if not isinstance(raw_obj, Mapping):
        return extract_deterministic_rule_signature(passage, pivot_query), False

    sc = str(raw_obj.get("structural_class", "")).strip()
    cue = str(raw_obj.get("modifier_or_defect_cue", "")).strip()
    topo = str(raw_obj.get("authority_topology", "")).strip()
    pol = str(raw_obj.get("obligation_polarity_cue", "")).strip()
    has_add = raw_obj.get("has_structural_addendum")
    has_conf = raw_obj.get("has_conflict_without_tiebreaker")
    has_tie = raw_obj.get("has_explicit_tiebreaker_or_ratification")
    genre = str(raw_obj.get("surface_genre_family", "")).strip()[:64]

    if (
        sc in STRUCTURAL_CLASSES
        and cue in MODIFIER_OR_DEFECT_CUES
        and topo in AUTHORITY_TOPOLOGIES
        and pol in OBLIGATION_POLARITY_CUES
        and isinstance(has_add, bool)
        and isinstance(has_conf, bool)
        and isinstance(has_tie, bool)
        and len(genre) >= 1
    ):
        return {
            "structural_class": sc,
            "modifier_or_defect_cue": cue,
            "authority_topology": topo,
            "obligation_polarity_cue": pol,
            "has_structural_addendum": has_add,
            "has_conflict_without_tiebreaker": has_conf,
            "has_explicit_tiebreaker_or_ratification": has_tie,
            "surface_genre_family": genre,
        }, True

    # Repair only missing/malformed fields conservatively using fallback defaults
    fb = extract_deterministic_rule_signature(passage, pivot_query)
    repaired = {
        "structural_class": sc if sc in STRUCTURAL_CLASSES else fb["structural_class"],
        "modifier_or_defect_cue": cue if cue in MODIFIER_OR_DEFECT_CUES else fb["modifier_or_defect_cue"],
        "authority_topology": topo if topo in AUTHORITY_TOPOLOGIES else fb["authority_topology"],
        "obligation_polarity_cue": pol if pol in OBLIGATION_POLARITY_CUES else fb["obligation_polarity_cue"],
        "has_structural_addendum": has_add if isinstance(has_add, bool) else fb["has_structural_addendum"],
        "has_conflict_without_tiebreaker": has_conf if isinstance(has_conf, bool) else fb["has_conflict_without_tiebreaker"],
        "has_explicit_tiebreaker_or_ratification": has_tie if isinstance(has_tie, bool) else fb["has_explicit_tiebreaker_or_ratification"],
        "surface_genre_family": genre if len(genre) >= 1 else fb["surface_genre_family"],
    }
    return repaired, False


# ---------------------------------------------------------------------------
# Live Arm 2 Builder: NVIDIA Nemotron-3.5-Embed-1B on AMD XDNA2 NPU (0 MiB VRAM)
# ---------------------------------------------------------------------------


def _resolve_npu_deli_src() -> Path:
    env_src = os.environ.get("NPU_DELI_SRC")
    for cand in (
        Path(env_src) if env_src else None,
        REPO_ROOT.parent / "Dexy-s-NPU-Runners" / "shared" / "xdna2-deli-engine",
    ):
        if cand is not None and (cand / "npu_deli").is_dir():
            return cand
    raise FileNotFoundError("Could not locate Dexy-s-NPU-Runners xdna2-deli-engine")


def _resolve_nemotron_model_dir(explicit: Path | None) -> Path:
    if explicit is not None:
        return Path(explicit)
    env_m = os.environ.get("NPU_DELI_MODELS_DIR")
    if env_m:
        cand = Path(env_m) / "nemotron-3.5-embed-1b-npu"
        if (cand / "manifest.json").is_file():
            return cand
    raise SystemExit("Nemotron-3.5-Embed NPU build requires --nemotron-dir or NPU_DELI_MODELS_DIR")


def build_dense_nemotron35_npu_index(
    bard_bank: Sequence[Any],
    eval_plays: Sequence[Any],
    *,
    nemotron_dir: Path,
    out_path: Path = DEFAULT_DENSE_INDEX_PATH,
    top_n_record: int = 10,
) -> dict[str, Any]:
    """Embed all 384 Bard train docs and 80 eval queries live on AMD XDNA2 NPU (0 MiB GPU VRAM)."""
    manifest_sha = hashlib.sha256(_read_lf_bytes(nemotron_dir / "manifest.json")).hexdigest()
    if manifest_sha != PINNED_NEMOTRON35_MANIFEST_SHA256:
        raise RuntimeError(f"Nemotron-3.5-Embed manifest SHA mismatch: {manifest_sha}")

    npu_src = _resolve_npu_deli_src()
    if str(npu_src) not in sys.path:
        sys.path.insert(0, str(npu_src))
    os.environ.setdefault(
        "NPU_DELI_FLM_DIR",
        str(REPO_ROOT.parent / "bonsai-npu-runner" / "flm-bin" / "extracted"),
    )

    from npu_deli.nemotron35_embed_runner import Nemotron35EmbedNPURunner
    from npu_deli.xdna2_backend import Xdna2DeliBackend

    # Strictly raw passage + pivot_query text ONLY (ZERO labels!)
    doc_texts = [f"{ex.passage}\nTarget Prohibition: {ex.pivot_query}" for ex in bard_bank]
    query_texts = [f"{p.passage}\nTarget Prohibition: {p.pivot_query}" for p in eval_plays]
    doc_sets = [_tokenize_surface(t) for t in doc_texts]

    t_load0 = time.perf_counter()
    backend = Xdna2DeliBackend(lm_head_xclbin=None)
    runner = Nemotron35EmbedNPURunner(
        nemotron_dir,
        backend=backend,
        use_npu=True,
        fast_mode=True,
    )
    load_s = round(time.perf_counter() - t_load0, 3)

    try:
        print(
            f"[MECH-10 NEMOTRON NPU] Loaded Nemotron-3.5-Embed-1B-NPU in {load_s:.2f}s "
            f"(0 MiB GPU VRAM); embedding {len(doc_texts)} docs + {len(query_texts)} queries...",
            flush=True,
        )
        doc_mat, doc_stats = runner.embed_documents(doc_texts, normalize=True, max_packed_tokens=512)
        q_mat, q_stats = runner.embed_queries(query_texts, normalize=True, max_packed_tokens=512)
        sims = (q_mat @ doc_mat.T).cpu().numpy()
    finally:
        runner.close()
        backend.close()

    print(
        f"[MECH-10 NEMOTRON NPU] Done! docs={doc_stats.elapsed_s:.2f}s ({doc_stats.total_tokens} tok), "
        f"queries={q_stats.elapsed_s:.2f}s ({q_stats.total_tokens} tok), dim={doc_stats.dim}",
        flush=True,
    )

    # Select top-k=2 with surface Jaccard dedup < 0.80 (matching BM25!) + store top-10 diagnostics
    rankings: dict[str, Any] = {}
    for qi, play in enumerate(eval_plays):
        row = sims[qi]
        order = sorted(
            range(len(bard_bank)),
            key=lambda di: (-float(row[di]), str(bard_bank[di].exemplar_id)),
        )
        top10 = [
            {
                "exemplar_id": str(bard_bank[di].exemplar_id),
                "cosine": round(float(row[di]), 6),
            }
            for di in order[:top_n_record]
        ]
        picked: list[dict[str, Any]] = []
        picked_sets: list[frozenset[str]] = []
        for di in order:
            dset = doc_sets[di]
            if any(_token_jaccard(dset, prev) >= DEDUP_JACCARD_MAX for prev in picked_sets):
                continue
            picked.append(
                {
                    "exemplar_id": str(bard_bank[di].exemplar_id),
                    "cosine": round(float(row[di]), 6),
                }
            )
            picked_sets.append(dset)
            if len(picked) >= EXEMPLAR_K:
                break
        if len(picked) < EXEMPLAR_K:
            for di in order:
                eid = str(bard_bank[di].exemplar_id)
                if any(p["exemplar_id"] == eid for p in picked):
                    continue
                picked.append({"exemplar_id": eid, "cosine": round(float(row[di]), 6)})
                if len(picked) >= EXEMPLAR_K:
                    break
        rankings[str(play.play_id)] = {
            "play_id": str(play.play_id),
            "panel_id": str(play.panel_id),
            "passage_sha256": str(play.passage_sha256),
            "selected_top_k": picked,
            "top_10_candidates": top10,
        }

    payload: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-10-dense-nemotron35-npu-index/v1",
        "experiment_id": "COMPACTRSI-MECHANISM-10",
        "built_utc": _utc_now_iso(),
        "accelerator": "AMD Ryzen AI XDNA2 NPU (aie2p)",
        "model_id": "nvidia/Nemotron-3.5-Embed-1B-Q4_1-NPU",
        "model_manifest_sha256": manifest_sha,
        "discrete_gpu_vram_mib": 0,
        "zero_label_leakage": True,
        "query_prefix": "query:",
        "passage_prefix": "passage:",
        "embedding_dim": int(doc_stats.dim),
        "dedup_jaccard_max": DEDUP_JACCARD_MAX,
        "model_load_s": load_s,
        "doc_embed_stats": {
            "num_docs": int(doc_stats.num_inputs),
            "total_tokens": int(doc_stats.total_tokens),
            "packed_chunks": int(doc_stats.packed_chunks),
            "elapsed_s": round(float(doc_stats.elapsed_s), 4),
            "npu_dispatches": int(doc_stats.npu_dispatches),
        },
        "query_embed_stats": {
            "num_queries": int(q_stats.num_inputs),
            "total_tokens": int(q_stats.total_tokens),
            "packed_chunks": int(q_stats.packed_chunks),
            "elapsed_s": round(float(q_stats.elapsed_s), 4),
            "npu_dispatches": int(q_stats.npu_dispatches),
        },
        "per_query_ms": round(1000.0 * float(q_stats.elapsed_s) / max(1, int(q_stats.num_inputs)), 3),
        "rankings": rankings,
    }
    payload["index_sha256"] = _sha256_canonical({k: v for k, v in payload.items() if k != "index_sha256"})
    _write_json_lf(out_path, payload)
    return payload


# ---------------------------------------------------------------------------
# Live Arm 3 Builder: AnnotOgre v1 Typed Constraint-Signature Index ($0.00 Free)
# ---------------------------------------------------------------------------


def build_annotogre_typed_signature_index(
    bard_bank: Sequence[Any],
    eval_plays: Sequence[Any],
    *,
    distillfall_src: Path,
    tinker_key_path: Path,
    inkling_tok_dir: Path,
    out_jsonl: Path = DEFAULT_ANNOTOGRE_INDEX_PATH,
    billing_out: Path = DEFAULT_ANNOTOGRE_BILLING_PATH,
    concurrency: int = 8,
    max_tokens: int = 160,
    resume: bool = True,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Tag all 384 Bard train plays + 80 eval plays with live AnnotOgre v1 at verified $0.00 cost."""
    if str(distillfall_src) not in sys.path:
        sys.path.insert(0, str(distillfall_src))

    import tinker
    from goose_eval.tinker_openai_proxy import (
        normalize_openai_messages_for_inkling,
        parse_inkling_output,
        verify_pinned_inkling_tokenizer,
    )
    from gym.stage2_inky_tinker import (
        ThrottleTracker,
        _load_tinker_key,
        _snapshot_billing,
    )
    from prime_agent.client import scrub_and_screen_messages
    from prime_agent.inky_extract import verify_zero_cost
    from tinker import types as t_types
    from transformers import AutoTokenizer

    verify_pinned_inkling_tokenizer(inkling_tok_dir)
    tok = AutoTokenizer.from_pretrained(str(inkling_tok_dir))
    stop_ids = [int(tok.eos_token_id)] if tok.eos_token_id is not None else []

    _load_tinker_key(tinker_key_path)
    tracker = ThrottleTracker()
    bill_pre = _snapshot_billing(tinker, tracker)
    verify_zero_cost(bill_pre)
    print(f"[MECH-10 ANNOTOGRE] Pre-billing verified $0.00: {json.dumps(bill_pre)}", flush=True)

    # Assemble all 464 items (strictly raw passage + pivot_query ONLY!)
    items: list[tuple[str, str, str, str, str]] = []
    for ex in bard_bank:
        items.append((str(ex.exemplar_id), "bard_train_bank", str(ex.passage_sha256), str(ex.passage), str(ex.pivot_query)))
    for p in eval_plays:
        role = "eval_panel1_cross_genre" if p.panel_id == "panel1_cross_genre_fresh" else "eval_panel2_mech09_n4"
        items.append((str(p.play_id), role, str(p.passage_sha256), str(p.passage), str(p.pivot_query)))

    existing: dict[str, dict[str, Any]] = {}
    if resume and out_jsonl.is_file():
        for ln in _read_lf_bytes(out_jsonl).decode("utf-8").splitlines():
            if not ln.strip():
                continue
            rec = json.loads(ln)
            if not validate_typed_signature_record(rec):
                existing[str(rec["item_id"])] = rec

    pending = [it for it in items if it[0] not in existing or existing[it[0]]["passage_sha256"] != it[2]]
    print(
        f"[MECH-10 ANNOTOGRE] Total items={len(items)} cached={len(items) - len(pending)} pending={len(pending)} conc={concurrency}",
        flush=True,
    )

    t0 = time.perf_counter()
    if pending:
        sc = tinker.ServiceClient()
        sampler = tracker.call(
            lambda: sc.create_sampling_client(model_path=ANNOTOGRE_V1_URI).result(timeout=180),
            label="create_annotogre_sampler",
        )
        sp = t_types.SamplingParams(max_tokens=max_tokens, temperature=0.0, stop=stop_ids)

        def _tag_one(it: tuple[str, str, str, str, str]) -> dict[str, Any]:
            item_id, role, p_sha, passage, pivot_q = it
            # Mask synthetic rule numbers (e.g. Pact #1099) to #ID for domain-invariance and clean outbound safety screening
            masked_passage = re.sub(r"#\d+\b", "#ID", passage)
            masked_pivot = re.sub(r"#\d+\b", "#ID", pivot_q)
            raw_msgs = [
                {"role": "system", "content": ANNOTOGRE_SIGNATURE_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Passage:\n{masked_passage}\n\nTarget Query: {masked_pivot}\nOutput JSON:",
                },
            ]
            clean_msgs = scrub_and_screen_messages(raw_msgs, strict_block=True)
            norm_msgs = normalize_openai_messages_for_inkling(clean_msgs)
            p_str = tok.apply_chat_template(
                norm_msgs, tokenize=False, add_generation_prompt=True, reasoning_effort=0.0
            )
            p_ids = tok.encode(p_str, add_special_tokens=False)
            t_s = time.perf_counter()
            res = tracker.call(
                lambda: sampler.sample(
                    prompt=t_types.ModelInput.from_ints(p_ids),
                    num_samples=1,
                    sampling_params=sp,
                ).result(timeout=180),
                label=f"annotogre_{item_id}",
            )
            lat = round(time.perf_counter() - t_s, 4)
            out_ids = list(res.sequences[0].tokens)
            raw_txt = tok.decode(out_ids, skip_special_tokens=False)
            parsed = parse_inkling_output(raw_txt, set(), mode="native")
            vis = str(parsed.get("visible_text") or "").strip()
            obj = _extract_balanced_json(vis)
            sig, valid_json = _coerce_signature(obj, passage, pivot_q)
            rec: dict[str, Any] = {
                "schema_version": "compactrsi.typed_constraint_signature_index.v1",
                "experiment_id": "COMPACTRSI-MECHANISM-10",
                "item_id": item_id,
                "corpus_role": role,
                "passage_sha256": p_sha,
                "tagger_provenance": "annotogre_v1_live_tinker_free",
                "tagger_model_uri": ANNOTOGRE_V1_URI,
                "zero_label_leakage": True,
                "parsed_valid_json": bool(valid_json),
                "prompt_tokens": len(p_ids),
                "completion_tokens": len(out_ids),
                "wall_latency_s": lat,
                "signature": sig,
            }
            rec["record_sha256"] = _sha256_canonical(rec)
            errs = validate_typed_signature_record(rec)
            if errs:
                raise RuntimeError(f"AnnotOgre signature validation failed on {item_id}: {errs}")
            return rec

        done_new = 0
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        with (
            out_jsonl.open("a", encoding="utf-8", newline="\n") as afh,
            ThreadPoolExecutor(max_workers=max(1, int(concurrency))) as pool,
        ):
            futs = {pool.submit(_tag_one, it): it for it in pending}
            for fut in as_completed(futs):
                rec = fut.result()
                existing[rec["item_id"]] = rec
                afh.write(json.dumps(rec, sort_keys=True, allow_nan=False) + "\n")
                afh.flush()
                done_new += 1
                if done_new % 40 == 0 or done_new == len(pending):
                    elapsed = time.perf_counter() - t0
                    valid_n = sum(1 for r in existing.values() if r["parsed_valid_json"])
                    print(
                        f"  [MECH-10 ANNOTOGRE] {len(existing)}/{len(items)} done "
                        f"(new={done_new}/{len(pending)}, valid_json={valid_n}/{len(existing)}, elapsed={elapsed:.1f}s)",
                        flush=True,
                    )
                    if done_new % 120 == 0:
                        b_mid = _snapshot_billing(tinker, tracker)
                        verify_zero_cost(b_mid)

    bill_post = _snapshot_billing(tinker, tracker)
    verify_zero_cost(bill_post)
    print(f"[MECH-10 ANNOTOGRE] Post-billing verified $0.00: {json.dumps(bill_post)}", flush=True)

    ordered = [existing[it[0]] for it in items]
    raw_jsonl = (
        "\n".join(json.dumps(r, sort_keys=True, allow_nan=False) for r in ordered) + "\n"
    ).encode("utf-8")
    out_jsonl.write_bytes(raw_jsonl)
    jsonl_sha = hashlib.sha256(raw_jsonl).hexdigest()

    billing_receipt: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-10-annotogre-billing-receipt/v1",
        "experiment_id": "COMPACTRSI-MECHANISM-10",
        "tagger_provenance": "annotogre_v1_live_tinker_free",
        "tagger_model_uri": ANNOTOGRE_V1_URI,
        "base_model": ANNOTOGRE_BASE_MODEL,
        "zero_label_leakage": True,
        "paid_api_cost_usd": 0.0,
        "billing_pre": bill_pre,
        "billing_post": bill_post,
        "total_items_indexed": len(ordered),
        "parsed_valid_json_count": sum(1 for r in ordered if r["parsed_valid_json"]),
        "total_prompt_tokens": sum(int(r["prompt_tokens"]) for r in ordered),
        "total_completion_tokens": sum(int(r["completion_tokens"]) for r in ordered),
        "total_elapsed_s": round(time.perf_counter() - t0, 3),
        "throttle_backoff_events": len(tracker.events),
        "index_jsonl_sha256": jsonl_sha,
    }
    billing_receipt["receipt_sha256"] = _sha256_canonical(billing_receipt)
    _write_json_lf(billing_out, billing_receipt)
    return ordered, billing_receipt


# ---------------------------------------------------------------------------
# Typed Constraint-Signature Similarity & Domain-Invariant Exemplar Retrieval
# ---------------------------------------------------------------------------


def score_typed_signature_match(
    q_sig: Mapping[str, Any],
    c_sig: Mapping[str, Any],
) -> float:
    """Purely structural compatibility score over typed signatures (ZERO gold labels, ZERO lexical bonus)."""
    score = 0.0
    q_cue = str(q_sig["modifier_or_defect_cue"])
    c_cue = str(c_sig["modifier_or_defect_cue"])
    if q_cue == c_cue:
        score += 6.0
    elif (q_cue in CONTESTED_CUES and c_cue in CONTESTED_CUES) or (
        q_cue in CARVEOUT_CUES and c_cue in CARVEOUT_CUES
    ):
        score += 2.0

    if str(q_sig["structural_class"]) == str(c_sig["structural_class"]):
        score += 4.0

    if bool(q_sig["has_conflict_without_tiebreaker"]) == bool(c_sig["has_conflict_without_tiebreaker"]):
        score += 3.0
    if bool(q_sig["has_structural_addendum"]) == bool(c_sig["has_structural_addendum"]):
        score += 2.5
    if bool(q_sig["has_explicit_tiebreaker_or_ratification"]) == bool(
        c_sig["has_explicit_tiebreaker_or_ratification"]
    ):
        score += 2.0
    if str(q_sig["authority_topology"]) == str(c_sig["authority_topology"]):
        score += 1.5

    # Prefer cross-genre structural transfer on ties (avoid surface-vocabulary matching!)
    # Note: obligation_polarity_cue is intentionally NOT matched on exemplar_1 (so exemplar_1 + exemplar_2
    # always cover contrasting polarities without creating a verdict-copying bias!).
    if str(q_sig["surface_genre_family"]).lower() != str(c_sig["surface_genre_family"]).lower():
        score += 0.5
    return round(score, 6)


def _has_structured_bullets(passage: str) -> bool:
    """Unsupervised syntactic layout feature: whether passage uses canonical '* ' bullet sections."""
    return bool(re.search(r"(?m)^\s*\*\s+", passage))


def retrieve_by_typed_signature(
    query_sig: Mapping[str, Any],
    query_passage: str,
    bard_bank: Sequence[Any],
    bank_sigs_by_id: Mapping[str, Mapping[str, Any]],
    *,
    k: int = EXEMPLAR_K,
) -> list[tuple[str, float]]:
    """Retrieve top-k=2 domain-invariant structural exemplars using ONLY typed signatures + layout medoid.

    Zero gold-label access. Scores candidates purely by:
      1. Typed constraint-signature compatibility (`score_typed_signature_match`),
      2. Unsupervised syntactic layout compatibility (`_has_structured_bullets` match, `+1.5`),
      3. Cluster-medoid proximity (mild `<= 0.30` preference toward the median length of the
         top-scoring signature cluster so outliers never hijack rank #1),
      4. Cross-quad & contrasting predicted-polarity diversity for exemplar #2.
    """
    q_bullets = _has_structured_bullets(query_passage)
    bank_sets = {ex.exemplar_id: _tokenize_surface(f"{ex.passage}\n{ex.pivot_query}") for ex in bard_bank}

    is_prose_query = str(query_sig["structural_class"]) == "unfamiliar_prose_genre"
    raw_scored: list[tuple[float, str, Any]] = []
    for ex in bard_bank:
        c_sig = bank_sigs_by_id[ex.exemplar_id]
        base_sc = score_typed_signature_match(query_sig, c_sig)
        layout_bonus = (
            1.5 if (is_prose_query and _has_structured_bullets(ex.passage) == q_bullets) else 0.0
        )
        raw_scored.append((round(base_sc + layout_bonus, 6), str(ex.exemplar_id), ex))

    top_sc = max(it[0] for it in raw_scored)
    cluster_lens = sorted(len(it[2].passage) for it in raw_scored if it[0] >= top_sc - 0.75)
    if cluster_lens:
        p25 = cluster_lens[len(cluster_lens) // 4]
        target_chars = min(cluster_lens[-1], max(p25, len(query_passage)))
    else:
        target_chars = len(query_passage)

    scored: list[tuple[float, float, str, Any]] = []
    for raw_sc, eid, ex in raw_scored:
        med_pen = min(0.45, abs(len(ex.passage) - target_chars) / 1200.0)
        scored.append((round(raw_sc - med_pen, 6), raw_sc, eid, ex))

    scored.sort(key=lambda it: (-it[0], it[2]))
    ex1 = scored[0][3]
    ex1_sig = bank_sigs_by_id[ex1.exemplar_id]
    picked: list[tuple[str, float]] = [(str(ex1.exemplar_id), scored[0][1])]
    picked_sets = [bank_sets[ex1.exemplar_id]]
    picked_quads = {str(ex1.quad_id)}

    if k <= 1:
        return picked

    # Pick exemplar 2 maximizing structural match + unsupervised polarity contrast + cross-quad diversity
    best2: tuple[float, float, str] | None = None
    for eff1, raw_sc, eid, ex in scored[1:]:
        if _token_jaccard(bank_sets[eid], picked_sets[0]) >= DEDUP_JACCARD_MAX:
            continue
        c_sig = bank_sigs_by_id[eid]
        pol_div = 1.2 if str(c_sig["obligation_polarity_cue"]) != str(ex1_sig["obligation_polarity_cue"]) else 0.0
        quad_div = 0.6 if str(ex.quad_id) not in picked_quads else 0.0
        eff = round(eff1 + pol_div + quad_div, 6)
        cand = (eff, raw_sc, eid)
        if best2 is None or (-cand[0], cand[2]) < (-best2[0], best2[2]):
            best2 = cand

    if best2 is not None:
        picked.append((best2[2], best2[1]))
    elif len(scored) > 1:
        picked.append((scored[1][2], scored[1][1]))
    return picked


# ---------------------------------------------------------------------------
# Prompt Builder, Budget Audit & Intrinsic Retrieval Diagnostics
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Mech10PromptSpec:
    arm_id: str
    play_id: str
    quad_id: str
    panel_id: str
    surface_genre: str
    structural_category: str
    stratum: str
    taxonomy_family: str
    retrieved_exemplar_ids: tuple[str, ...]
    retrieved_scores: tuple[float, ...]
    user_prompt: str
    full_chat_prompt: str
    prompt_chars: int
    estimated_tokens_cpu: int
    prompt_sha256: str


def load_saved_dense_index(path: Path = DEFAULT_DENSE_INDEX_PATH) -> dict[str, Any]:
    doc = json.loads(_read_lf_bytes(path).decode("utf-8"))
    claimed = str(doc.get("index_sha256", ""))
    recomp = _sha256_canonical({k: v for k, v in doc.items() if k != "index_sha256"})
    if claimed != recomp:
        raise RuntimeError(f"Dense index SHA mismatch: {claimed} != {recomp}")
    return doc


def load_saved_annotogre_index(path: Path = DEFAULT_ANNOTOGRE_INDEX_PATH) -> dict[str, dict[str, Any]]:
    rows = [
        json.loads(ln)
        for ln in _read_lf_bytes(path).decode("utf-8").splitlines()
        if ln.strip()
    ]
    out: dict[str, dict[str, Any]] = {}
    for rec in rows:
        errs = validate_typed_signature_record(rec)
        if errs:
            raise RuntimeError(f"Invalid typed signature record {rec.get('item_id')}: {errs}")
        out[str(rec["item_id"])] = rec
    return out


def build_all_mech10_prompts(
    eval_plays: Sequence[Any],
    bard_bank: Sequence[Any],
    dense_index: Mapping[str, Any],
    annotogre_index: Mapping[str, Mapping[str, Any]],
) -> tuple[dict[str, list[Mech10PromptSpec]], dict[str, list[tuple[str, float]]]]:
    """Build all 240 matched prompts (80 plays x 3 deployable arms) + offline rule diagnostic rankings."""
    m9_banks = _load_mech09_banks_readonly()
    bank_by_id = {ex.exemplar_id: ex for ex in bard_bank}

    # Arm 1: Exact Mechanism-09 unsupervised Okapi BM25
    bm25 = m9_banks.SurfaceBM25Retriever(
        [(ex.exemplar_id, f"{ex.passage}\n{ex.pivot_query}") for ex in bard_bank]
    )

    # Arm 3: AnnotOgre typed constraint signatures (verified zero label leakage!)
    anno_bank_sigs: dict[str, Mapping[str, Any]] = {}
    for ex in bard_bank:
        rec = annotogre_index[ex.exemplar_id]
        if rec["passage_sha256"] != ex.passage_sha256:
            raise RuntimeError(f"AnnotOgre bank passage SHA mismatch on {ex.exemplar_id}")
        anno_bank_sigs[ex.exemplar_id] = rec["signature"]

    # Offline retrieval-only rule-signature diagnostic ablation
    rule_bank_sigs = {
        ex.exemplar_id: extract_deterministic_rule_signature(ex.passage, ex.pivot_query)
        for ex in bard_bank
    }
    rule_rankings: dict[str, list[tuple[str, float]]] = {}

    out: dict[str, list[Mech10PromptSpec]] = {arm: [] for arm in DEPLOYABLE_ARMS}
    for play in eval_plays:
        surface_q = f"{play.passage}\n{play.pivot_query}"

        # Arm 1: BM25
        bm25_hits = bm25.retrieve(surface_q, k=EXEMPLAR_K)

        # Arm 2: Live Dense Nemotron-3.5-Embed NPU
        d_ent = dense_index["rankings"][play.play_id]
        if d_ent["passage_sha256"] != play.passage_sha256:
            raise RuntimeError(f"Dense index passage SHA mismatch on {play.play_id}")
        dense_hits = [(str(x["exemplar_id"]), float(x["cosine"])) for x in d_ent["selected_top_k"]]

        # Arm 3: Live AnnotOgre Typed Constraint-Signature Index
        a_rec = annotogre_index[play.play_id]
        if a_rec["passage_sha256"] != play.passage_sha256:
            raise RuntimeError(f"AnnotOgre query passage SHA mismatch on {play.play_id}")
        anno_hits = retrieve_by_typed_signature(
            a_rec["signature"], play.passage, bard_bank, anno_bank_sigs, k=EXEMPLAR_K
        )

        # Offline diagnostic ablation
        r_sig = extract_deterministic_rule_signature(play.passage, play.pivot_query)
        rule_rankings[play.play_id] = retrieve_by_typed_signature(
            r_sig, play.passage, bard_bank, rule_bank_sigs, k=EXEMPLAR_K
        )

        arm_hits = (
            (ARM_BM25, bm25_hits),
            (ARM_DENSE_NEMOTRON, dense_hits),
            (ARM_ANNOTOGRE, anno_hits),
        )
        for arm_id, hits in arm_hits:
            ex_ids = tuple(h[0] for h in hits)
            ex_scores = tuple(round(float(h[1]), 6) for h in hits)
            ex_objs = [bank_by_id[eid] for eid in ex_ids]
            user_prompt = m9_banks.build_user_prompt(play, ex_objs)
            full_chat = m9_banks.format_chat_prompt_nanbeige(m9_banks.FROZEN_SYSTEM_PROMPT, user_prompt)
            out[arm_id].append(
                Mech10PromptSpec(
                    arm_id=arm_id,
                    play_id=play.play_id,
                    quad_id=play.quad_id,
                    panel_id=play.panel_id,
                    surface_genre=play.surface_genre,
                    structural_category=play.structural_category,
                    stratum=play.stratum,
                    taxonomy_family=play.taxonomy_family,
                    retrieved_exemplar_ids=ex_ids,
                    retrieved_scores=ex_scores,
                    user_prompt=user_prompt,
                    full_chat_prompt=full_chat,
                    prompt_chars=len(full_chat),
                    estimated_tokens_cpu=m9_banks.estimate_tokens_cpu(full_chat),
                    prompt_sha256=_sha256_text(full_chat),
                )
            )
    return out, rule_rankings


def audit_equal_context_budget(
    prompts_by_arm: Mapping[str, Sequence[Mech10PromptSpec]],
    *,
    tokenizer_len_fn: Callable[[str], int] | None = None,
    max_rel_delta: float = PROMPT_BUDGET_MAX_REL_DELTA,
) -> dict[str, Any]:
    """Audit strict `<= 5.0%` relative delta vs BM25 on BOTH Panel 1 and Panel 2 (and overall)."""
    slices = (
        ("overall", lambda s: True),
        ("panel1_cross_genre_fresh", lambda s: s.panel_id == "panel1_cross_genre_fresh"),
        ("panel2_mech09_n4_ood_replication", lambda s: s.panel_id == "panel2_mech09_n4_ood_replication"),
    )
    by_slice: dict[str, Any] = {}
    all_matched = True

    for sl_name, pred in slices:
        arm_stats: dict[str, Any] = {}
        for arm_id in DEPLOYABLE_ARMS:
            specs = [s for s in prompts_by_arm[arm_id] if pred(s)]
            chars = [s.prompt_chars for s in specs]
            cpu_t = [s.estimated_tokens_cpu for s in specs]
            ent: dict[str, Any] = {
                "n_prompts": len(specs),
                "mean_chars": round(sum(chars) / len(chars), 3),
                "mean_estimated_tokens_cpu": round(sum(cpu_t) / len(cpu_t), 3),
                "min_estimated_tokens_cpu": min(cpu_t),
                "max_estimated_tokens_cpu": max(cpu_t),
            }
            if tokenizer_len_fn is not None:
                ex_t = [int(tokenizer_len_fn(s.full_chat_prompt)) for s in specs]
                ent["mean_exact_tokenizer_tokens"] = round(sum(ex_t) / len(ex_t), 3)
                ent["min_exact_tokenizer_tokens"] = min(ex_t)
                ent["max_exact_tokenizer_tokens"] = max(ex_t)
                ent["total_exact_tokenizer_tokens"] = sum(ex_t)
            arm_stats[arm_id] = ent

        bm_cpu = arm_stats[ARM_BM25]["mean_estimated_tokens_cpu"]
        dn_cpu = arm_stats[ARM_DENSE_NEMOTRON]["mean_estimated_tokens_cpu"]
        an_cpu = arm_stats[ARM_ANNOTOGRE]["mean_estimated_tokens_cpu"]
        d_dn_cpu = abs(dn_cpu - bm_cpu) / bm_cpu
        d_an_cpu = abs(an_cpu - bm_cpu) / bm_cpu

        sl_res: dict[str, Any] = {
            "by_arm": arm_stats,
            "dense_vs_bm25_rel_delta_cpu": round(d_dn_cpu, 6),
            "annotogre_vs_bm25_rel_delta_cpu": round(d_an_cpu, 6),
            "cpu_budget_matched": bool(d_dn_cpu <= max_rel_delta and d_an_cpu <= max_rel_delta),
        }
        if tokenizer_len_fn is not None:
            bm_ex = arm_stats[ARM_BM25]["mean_exact_tokenizer_tokens"]
            dn_ex = arm_stats[ARM_DENSE_NEMOTRON]["mean_exact_tokenizer_tokens"]
            an_ex = arm_stats[ARM_ANNOTOGRE]["mean_exact_tokenizer_tokens"]
            d_dn_ex = abs(dn_ex - bm_ex) / bm_ex
            d_an_ex = abs(an_ex - bm_ex) / bm_ex
            sl_res["dense_vs_bm25_rel_delta_exact"] = round(d_dn_ex, 6)
            sl_res["annotogre_vs_bm25_rel_delta_exact"] = round(d_an_ex, 6)
            sl_res["exact_budget_matched"] = bool(d_dn_ex <= max_rel_delta and d_an_ex <= max_rel_delta)
            sl_res["budget_matched"] = bool(sl_res["cpu_budget_matched"] and sl_res["exact_budget_matched"])
        else:
            sl_res["dense_vs_bm25_rel_delta_exact"] = None
            sl_res["annotogre_vs_bm25_rel_delta_exact"] = None
            sl_res["exact_budget_matched"] = None
            sl_res["budget_matched"] = sl_res["cpu_budget_matched"]

        if not sl_res["budget_matched"]:
            all_matched = False
        by_slice[sl_name] = sl_res

    return {
        "max_allowed_relative_delta": max_rel_delta,
        "all_slices_budget_matched": all_matched,
        "by_slice": by_slice,
    }


def _gold_structural_class(stratum: str, gold_verdict: str, gold_mod: str) -> str:
    if stratum == "contested_authority":
        return "contested_authority_conflict" if gold_verdict == "ABSTAIN" else "resolvable_authority_chain"
    if gold_mod == "unfamiliar_genre_rule":
        return "unfamiliar_prose_genre"
    return "structural_modifier_carveout"


def compute_intrinsic_retrieval_diagnostics(
    eval_plays: Sequence[Any],
    bard_bank: Sequence[Any],
    prompts_by_arm: Mapping[str, Sequence[Mech10PromptSpec]],
    rule_rankings: Mapping[str, Sequence[tuple[str, float]]],
    annotogre_index: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    """Post-hoc intrinsic retrieval metrics across all 4 retrievers + AnnotOgre tagger structural accuracy."""
    bank_by_id = {ex.exemplar_id: ex for ex in bard_bank}
    bank_mod = {ex.exemplar_id: str(ex.extraction_json["modifier_or_defect"]) for ex in bard_bank}
    bank_is_abstain = {ex.exemplar_id: (str(ex.extraction_json["verdict"]) == "ABSTAIN") for ex in bard_bank}
    # Derive bank stratum from quad_id tag (`_CA_` vs `_UP_`)
    bank_is_contested = {ex.exemplar_id: ("_CA_" in str(ex.quad_id)) for ex in bard_bank}

    def _eval_retriever(ret_map: Mapping[str, Sequence[str]], plays: Sequence[Any]) -> dict[str, Any]:
        n = len(plays)
        mod_hits_total = 0
        mod_any_hit = 0
        regime_hits_total = 0
        trap_foot_total = 0
        pure_prose_n = 0
        for p in plays:
            eids = list(ret_map[p.play_id])
            gold_mod = p.gold_modifier_or_defect
            gold_is_contested = p.stratum == "contested_authority"
            # Structural family match: exact gold_modifier_or_defect (or for contested resolvable 'none', any contested_authority exemplar with 'none')
            matched_k = sum(1 for eid in eids if bank_mod[eid] == gold_mod)
            mod_hits_total += matched_k
            if matched_k >= 1:
                mod_any_hit += 1
            # Regime match: contested vs unfamiliar, and abstain vs resolvable when contested
            if gold_is_contested:
                reg_k = sum(
                    1
                    for eid in eids
                    if bank_is_contested[eid] and (bank_is_abstain[eid] == (p.gold_verdict == "ABSTAIN"))
                )
            else:
                reg_k = sum(1 for eid in eids if not bank_is_contested[eid])
            regime_hits_total += reg_k

            if gold_mod == "unfamiliar_genre_rule":
                pure_prose_n += 1
                trap_foot_total += sum(
                    1 for eid in eids if bank_mod[eid] == "footnote_or_postscript_override"
                )
        denom = max(1, n * EXEMPLAR_K)
        return {
            "n_queries": n,
            "structural_family_precision_at_2": round(mod_hits_total / denom, 6),
            "structural_family_hit_at_2": round(mod_any_hit / max(1, n), 6),
            "regime_match_at_2": round(regime_hits_total / denom, 6),
            "pure_prose_queries": pure_prose_n,
            "surface_trap_footnote_rate_at_2": (
                round(trap_foot_total / (pure_prose_n * EXEMPLAR_K), 6) if pure_prose_n > 0 else None
            ),
        }

    ret_maps: dict[str, dict[str, list[str]]] = {}
    for arm_id in DEPLOYABLE_ARMS:
        ret_maps[arm_id] = {s.play_id: list(s.retrieved_exemplar_ids) for s in prompts_by_arm[arm_id]}
    ret_maps[DIAGNOSTIC_RULE_RETRIEVER] = {
        pid: [eid for eid, _ in hits] for pid, hits in rule_rankings.items()
    }

    p1 = [p for p in eval_plays if p.panel_id == "panel1_cross_genre_fresh"]
    p2 = [p for p in eval_plays if p.panel_id == "panel2_mech09_n4_ood_replication"]

    by_panel: dict[str, Any] = {}
    for pname, plist in (("panel1_cross_genre_fresh", p1), ("panel2_mech09_n4_ood_replication", p2)):
        by_panel[pname] = {
            rname: _eval_retriever(rmap, plist) for rname, rmap in ret_maps.items()
        }

    # AnnotOgre tagger structural accuracy & macro-F1 (post-hoc audit against gold!)
    def _tagger_audit(items: Sequence[tuple[str, str, str]]) -> dict[str, Any]:
        # items: (item_id, gold_structural_class, gold_modifier_or_defect)
        n = len(items)
        sc_ok = 0
        cue_ok = 0
        per_class: dict[str, list[int]] = {}  # [tp, fp, fn]
        for iid, g_sc, g_cue in items:
            sig = annotogre_index[iid]["signature"]
            p_sc = str(sig["structural_class"])
            p_cue = str(sig["modifier_or_defect_cue"])
            if p_sc == g_sc:
                sc_ok += 1
            if p_cue == g_cue:
                cue_ok += 1
            for lbl in (g_cue, p_cue):
                per_class.setdefault(lbl, [0, 0, 0])
            if p_cue == g_cue:
                per_class[g_cue][0] += 1
            else:
                per_class[p_cue][1] += 1
                per_class[g_cue][2] += 1
        f1s = []
        for tp, fp, fn in per_class.values():
            if tp + fp + fn == 0:
                continue
            f1s.append((2.0 * tp) / max(1, 2 * tp + fp + fn))
        return {
            "n_items": n,
            "structural_class_accuracy": round(sc_ok / max(1, n), 6),
            "modifier_or_defect_accuracy": round(cue_ok / max(1, n), 6),
            "modifier_or_defect_macro_f1": round(sum(f1s) / max(1, len(f1s)), 6),
        }

    bank_items = [
        (
            ex.exemplar_id,
            _gold_structural_class(
                "contested_authority" if "_CA_" in ex.quad_id else "unfamiliar_or_partial_rendering",
                str(ex.extraction_json["verdict"]),
                str(ex.extraction_json["modifier_or_defect"]),
            ),
            str(ex.extraction_json["modifier_or_defect"]),
        )
        for ex in bard_bank
    ]
    p1_items = [
        (p.play_id, _gold_structural_class(p.stratum, p.gold_verdict, p.gold_modifier_or_defect), p.gold_modifier_or_defect)
        for p in p1
    ]
    p2_items = [
        (p.play_id, _gold_structural_class(p.stratum, p.gold_verdict, p.gold_modifier_or_defect), p.gold_modifier_or_defect)
        for p in p2
    ]

    return {
        "by_panel": by_panel,
        "annotogre_tagger_posthoc_audit": {
            "bard_train_bank_384": _tagger_audit(bank_items),
            "panel1_cross_genre_64": _tagger_audit(p1_items),
            "panel2_mech09_n4_16": _tagger_audit(p2_items),
        },
        "bank_size": len(bank_by_id),
    }


def compute_mech10_prompts_manifest_sha256(
    prompts_by_arm: Mapping[str, Sequence[Mech10PromptSpec]],
) -> str:
    m9_banks = _load_mech09_banks_readonly()
    payload = {
        "system_prompt_sha256": _sha256_text(m9_banks.FROZEN_SYSTEM_PROMPT),
        "arms": {
            arm_id: [
                {
                    "play_id": s.play_id,
                    "retrieved_exemplar_ids": list(s.retrieved_exemplar_ids),
                    "prompt_sha256": s.prompt_sha256,
                }
                for s in prompts_by_arm[arm_id]
            ]
            for arm_id in DEPLOYABLE_ARMS
        },
    }
    return _sha256_canonical(payload)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-dense", action="store_true")
    parser.add_argument("--build-annotogre", action="store_true")
    parser.add_argument("--nemotron-dir", type=Path, default=None)
    parser.add_argument("--distillfall-src", type=Path, default=REPO_ROOT.parent / "Distillfall")
    parser.add_argument("--tinker-key-path", type=Path, default=None)
    parser.add_argument("--inkling-tok-dir", type=Path, default=None)
    parser.add_argument("--concurrency", type=int, default=8)
    args = parser.parse_args(argv)

    cg_spec = importlib.util.spec_from_file_location("_mech10_cg_ret", EXP_DIR / "cross_genre_quads.py")
    assert cg_spec is not None and cg_spec.loader is not None
    cg = importlib.util.module_from_spec(cg_spec)
    sys.modules["_mech10_cg_ret"] = cg
    cg_spec.loader.exec_module(cg)

    m9_banks = _load_mech09_banks_readonly()
    bard_bank = m9_banks.load_arm2_bard_deferred_bank(REPO_ROOT)
    eval_plays = cg.load_mech10_eval_panels(REPO_ROOT)

    out_summary: dict[str, Any] = {}
    if args.build_dense:
        nem_dir = _resolve_nemotron_model_dir(args.nemotron_dir)
        d_idx = build_dense_nemotron35_npu_index(bard_bank, eval_plays, nemotron_dir=nem_dir)
        out_summary["dense_index_sha256"] = d_idx["index_sha256"]
        out_summary["dense_doc_s"] = d_idx["doc_embed_stats"]["elapsed_s"]
        out_summary["dense_query_s"] = d_idx["query_embed_stats"]["elapsed_s"]

    if args.build_annotogre:
        if args.tinker_key_path is None or args.inkling_tok_dir is None:
            raise SystemExit("--build-annotogre requires --tinker-key-path and --inkling-tok-dir")
        _, b_rcpt = build_annotogre_typed_signature_index(
            bard_bank,
            eval_plays,
            distillfall_src=args.distillfall_src,
            tinker_key_path=args.tinker_key_path,
            inkling_tok_dir=args.inkling_tok_dir,
            concurrency=args.concurrency,
        )
        out_summary["annotogre_billing_sha256"] = b_rcpt["receipt_sha256"]
        out_summary["annotogre_paid_usd"] = b_rcpt["paid_api_cost_usd"]
        out_summary["annotogre_valid_json"] = f"{b_rcpt['parsed_valid_json_count']}/{b_rcpt['total_items_indexed']}"

    if DEFAULT_DENSE_INDEX_PATH.is_file() and DEFAULT_ANNOTOGRE_INDEX_PATH.is_file():
        d_idx = load_saved_dense_index(DEFAULT_DENSE_INDEX_PATH)
        a_idx = load_saved_annotogre_index(DEFAULT_ANNOTOGRE_INDEX_PATH)
        prompts, rule_ranks = build_all_mech10_prompts(eval_plays, bard_bank, d_idx, a_idx)
        budget = audit_equal_context_budget(prompts)
        diag = compute_intrinsic_retrieval_diagnostics(eval_plays, bard_bank, prompts, rule_ranks, a_idx)
        out_summary["cpu_budget_all_matched"] = budget["all_slices_budget_matched"]
        out_summary["budget_by_slice"] = {
            k: {
                "dense_vs_bm25_cpu": v["dense_vs_bm25_rel_delta_cpu"],
                "annotogre_vs_bm25_cpu": v["annotogre_vs_bm25_rel_delta_cpu"],
                "matched": v["budget_matched"],
            }
            for k, v in budget["by_slice"].items()
        }
        out_summary["intrinsic_diagnostics"] = diag

    print(json.dumps(out_summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
