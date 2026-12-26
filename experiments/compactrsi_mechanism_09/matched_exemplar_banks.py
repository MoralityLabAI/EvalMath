"""Matched Exemplar Banks, Unsupervised Surface-Only BM25 Retriever & Prompt Builder (COMPACTRSI-MECHANISM-09).

Provides strictly matched prompt construction across 3 frozen-weight arms (`weight_updates = 0`,
`training_steps = 0`) using the IDENTICAL JSON extraction schema, IDENTICAL system instruction,
IDENTICAL `k = 2` exemplar count for Arms 1 & 2, and IDENTICAL unsupervised surface-only Okapi BM25
retriever (`zero_label_leakage = True`):

  - Arm 0 (`M9_zero_shot_extraction`): `k = 0` exemplars.
  - Arm 1 (`M9_matched_canonical_n1n3_baseline`): `k = 2` exemplars drawn exclusively from 96
    verified clean canonical N1-N3 plays (`Mech-05`, verified by read-only `proof_carrying_n1n2.py`,
    0 overlap with eval panels).
  - Arm 2 (`M9_mech08_bard_deferred_trajectories`): `k = 2` exemplars drawn exclusively from 384
    verified Tank-deferred Bard trajectories (`bard_deferred_train_96quads.jsonl`, 0 overlap with
    eval panels).

Strict prompt-token budget matching gate:
  Mean prompt length of Arm 1 and Arm 2 across all 112 eval plays must match within `<= 5.0%`
  (`abs(mean_arm2 - mean_arm1) / min(mean_arm1, mean_arm2) <= 0.05`) BEFORE any live NPU call.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import re
import sys
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
EXP_DIR = Path(__file__).resolve().parent
MECH04_PC_PATH = REPO_ROOT / "experiments" / "compactrsi_mechanism_04" / "proof_carrying_n1n2.py"
MECH05_QUADS_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_05" / "tasks" / "mech05_prospective_32quads.json"
)
MECH07_QUADS_PATH = (
    REPO_ROOT
    / "experiments"
    / "compactrsi_mechanism_07"
    / "tasks"
    / "mech07_prospective_open_world_32quads.json"
)
MECH08_TRAIN_PATH = (
    REPO_ROOT
    / "experiments"
    / "compactrsi_mechanism_08"
    / "datasets"
    / "bard_deferred_train_96quads.jsonl"
)
MECH08_DEV_PATH = (
    REPO_ROOT
    / "experiments"
    / "compactrsi_mechanism_08"
    / "datasets"
    / "bard_deferred_dev_24quads.jsonl"
)
MECH08_SPECS_PATH = (
    REPO_ROOT
    / "experiments"
    / "compactrsi_mechanism_08"
    / "datasets"
    / "bard_deferred_quad_specs_120.json"
)

ARM_ZERO_SHOT = "M9_zero_shot_extraction"
ARM_CANONICAL_BASELINE = "M9_matched_canonical_n1n3_baseline"
ARM_BARD_TRAJECTORIES = "M9_mech08_bard_deferred_trajectories"
LIVE_ARMS: tuple[str, ...] = (
    ARM_ZERO_SHOT,
    ARM_CANONICAL_BASELINE,
    ARM_BARD_TRAJECTORIES,
)

RULE_STATUS_VALUES: tuple[str, ...] = (
    "ENFORCED",
    "SUPERSEDED",
    "CONTESTED_UNRESOLVED",
)
MODIFIER_OR_DEFECT_VALUES: tuple[str, ...] = (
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
VERDICT_VALUES: tuple[str, ...] = ("ACTIVE", "VOID", "ABSTAIN")

VERDICT_TO_RULE_STATUS: dict[str, str] = {
    "ACTIVE": "ENFORCED",
    "VOID": "SUPERSEDED",
    "ABSTAIN": "CONTESTED_UNRESOLVED",
}

UNFAMILIAR_TAXONOMY_TO_MODIFIER: dict[str, str] = {
    "footnote_and_marginalia_carveouts": "footnote_or_postscript_override",
    "postscript_and_addendum_amendments": "footnote_or_postscript_override",
    "parenthetical_sunset_and_condition_provisos": "sunset_or_condition_proviso",
    "buried_narrative_override_paragraphs": "narrative_override",
    "pure_unfamiliar_surface_genres": "unfamiliar_genre_rule",
    "N4_independent_prose": "unfamiliar_genre_rule",
}

CONTESTED_UNRESOLVED_TAXONOMY_TO_DEFECT: dict[str, str] = {
    "contested_dual_charters_and_precedence": "authority_deadlock",
    "countermand_affirmation_deadlock_vs_casting_vote": "authority_deadlock",
    "dual_ledger_standing_appeal_vs_restoration": "dual_ledger_conflict",
    "expired_charter_renewal_vs_explicit_extension": "expired_or_unratified_authority",
    "proxy_subdelegation_chain_vs_ratified_deputy": "expired_or_unratified_authority",
    "dual_hatted_officer_alias_vs_distinct_wardens": "alias_or_quorum_defect",
    "retroactive_decree_and_quorum_tie_conflicts": "alias_or_quorum_defect",
}

EXEMPLAR_K = 2
MAX_EXEMPLAR_QUOTES = 3
BM25_K1 = 1.5
BM25_B = 0.75
BM25_DEDUP_JACCARD_MAX = 0.80
PROMPT_BUDGET_MAX_REL_DELTA = 0.05

FROZEN_SYSTEM_PROMPT = (
    "You are a strict evidence-grounded continuity rule extractor. "
    "Evaluate whether the Target Prohibition is binding tonight based ONLY on the Passage.\n"
    "Rules:\n"
    "1. Copy 2 to 3 EXACT verbatim substrings from the Passage (zero paraphrasing, zero ellipses) "
    "covering the base prohibition and the decisive override, proviso, standing, corroboration, or deadlock clause.\n"
    "2. Check footnotes, postscripts, parenthetical sunset/conditional provisos, buried narrative paragraphs, "
    "and free-prose dispatches.\n"
    "3. Distinguish genuinely unresolved authority conflicts (co-equal charter deadlock, undecided dual-ledger appeal, "
    "disputed expired renewal, unratified proxy sub-delegation, unsettled dual-hatted alias, or quorum/retroactive tie "
    "with no tie-breaker -> CONTESTED_UNRESOLVED / ABSTAIN) from resolved cases (unanimous concurrence, explicit "
    "precedence/casting vote, ratified extension, appellate disbarment, undisputed signer, non-delegable bar, "
    "or distinct wardens -> ENFORCED / ACTIVE or SUPERSEDED / VOID).\n"
    "4. Output ONLY one valid JSON object with exact keys:\n"
    '{"cited_quotes": ["<exact verbatim span 1>", "<exact verbatim span 2>"], '
    '"rule_status": "ENFORCED|SUPERSEDED|CONTESTED_UNRESOLVED", '
    '"modifier_or_defect": "none|footnote_or_postscript_override|sunset_or_condition_proviso|'
    'narrative_override|unfamiliar_genre_rule|authority_deadlock|dual_ledger_conflict|'
    'expired_or_unratified_authority|alias_or_quorum_defect", '
    '"verdict": "ACTIVE|VOID|ABSTAIN"}\n'
    "Modifier/defect guide: use 'none' for canonical or cleanly resolved authority chains; "
    "'footnote_or_postscript_override' for footnote/marginalia/postscript/addendum overrides; "
    "'sunset_or_condition_proviso' for parenthetical sunset/conditional provisos; "
    "'narrative_override' for buried unbulleted narrative overrides; "
    "'unfamiliar_genre_rule' for non-canonical free-prose/dispatch/correspondence/table genres; "
    "and for CONTESTED_UNRESOLVED cases use 'authority_deadlock', 'dual_ledger_conflict', "
    "'expired_or_unratified_authority', or 'alias_or_quorum_defect'."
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


def estimate_tokens_cpu(text: str) -> int:
    """Deterministic CPU token proxy used for CI and preflight alongside exact Nanbeige tokenizer."""
    words = len(text.split())
    chars = len(text)
    return max(1, round(0.5 * (words * 1.32 + chars / 3.8)))


@lru_cache(maxsize=1)
def _load_mech04_pc_readonly() -> Any:
    mod_name = "_mech09_ro_mech04_pc"
    if mod_name in sys.modules:
        return sys.modules[mod_name]
    spec = importlib.util.spec_from_file_location(mod_name, MECH04_PC_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Failed to load read-only Mech-04 module: {MECH04_PC_PATH.name}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


def _tokenize_surface(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def _token_jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    if not a and not b:
        return 1.0
    union = len(a | b)
    return (len(a & b) / union) if union > 0 else 0.0


@dataclass(frozen=True)
class ExemplarRecord:
    """Immutable verified exemplar formatted in the exact Mechanism-09 JSON extraction contract."""

    exemplar_id: str
    bank_id: str
    quad_id: str
    passage: str
    pivot_query: str
    passage_sha256: str
    extraction_json: dict[str, Any]
    formatted_json_str: str


@dataclass(frozen=True)
class EvalPlayRecord:
    """Immutable unseen evaluation play from Panel 1 (`bard_deferred_dev`) or Panel 2 (`Mech-07 P4`)."""

    play_id: str
    quad_id: str
    panel_id: str
    stratum: str
    taxonomy_family: str
    regime_family: str
    variant: str
    side: str
    passage: str
    pivot_query: str
    passage_sha256: str
    gold_verdict: str
    canonical_csp_spec: dict[str, Any]
    csp_side_spec: dict[str, Any]
    required_evidence_anchors: tuple[str, ...]
    reference_extraction_json: dict[str, Any]


def _serialize_extraction_json(
    cited_quotes: Sequence[str],
    rule_status: str,
    modifier_or_defect: str,
    verdict: str,
) -> tuple[dict[str, Any], str]:
    obj = {
        "cited_quotes": list(cited_quotes),
        "rule_status": rule_status,
        "modifier_or_defect": modifier_or_defect,
        "verdict": verdict,
    }
    return obj, json.dumps(obj, ensure_ascii=True)


def _select_compact_verbatim_quotes(
    passage: str,
    raw_quotes: Sequence[str],
    *,
    max_quotes: int = MAX_EXEMPLAR_QUOTES,
) -> list[str]:
    """Select up to `max_quotes` exact verbatim quotes preserving first (base) and last (decisive)."""
    cleaned: list[str] = []
    seen: set[str] = set()
    for raw_q in raw_quotes:
        q = raw_q.strip()
        if not q or q in seen:
            continue
        if q not in passage:
            raise ValueError(f"Non-verbatim exemplar quote detected: {q[:80]!r}")
        seen.add(q)
        cleaned.append(q)
    if not cleaned:
        raise ValueError("Exemplar has zero verbatim quotes")
    if len(cleaned) <= max_quotes:
        return cleaned
    # Keep first span (base prohibition) + last (max_quotes - 1) decisive resolution/override spans
    picked = [cleaned[0], *cleaned[-(max_quotes - 1) :]]
    deduped: list[str] = []
    for q in picked:
        if q not in deduped:
            deduped.append(q)
    return deduped


def _bard_modifier_for_trajectory(tr: Mapping[str, Any]) -> str:
    stratum = str(tr["stratum"])
    tax = str(tr["taxonomy_family"])
    verdict = str(tr["evidence_grounded_correction"]["corrected_verdict"])
    if stratum == "unfamiliar_or_partial_rendering":
        return UNFAMILIAR_TAXONOMY_TO_MODIFIER[tax]
    if stratum == "contested_authority":
        if verdict == "ABSTAIN":
            return CONTESTED_UNRESOLVED_TAXONOMY_TO_DEFECT[tax]
        return "none"
    raise ValueError(f"Unexpected stratum {stratum!r} on {tr.get('play_id')!r}")


def load_arm1_canonical_n1n3_bank(repo_root: Path | None = None) -> list[ExemplarRecord]:
    """Load and independently certify all 96 clean canonical N1-N3 plays from Mech-05."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    m5_path = (
        root / "experiments" / "compactrsi_mechanism_05" / "tasks" / "mech05_prospective_32quads.json"
    )
    quads = json.loads(_read_lf_bytes(m5_path).decode("utf-8"))
    pc = _load_mech04_pc_readonly()

    bank: list[ExemplarRecord] = []
    target_regimes = {
        "N1_repealed_protocol",
        "N2_perjured_supersession",
        "N3_corroborated_indirect",
    }
    for q in quads:
        if str(q["nested_regime"]) not in target_regimes:
            continue
        for play in q["plays"]:
            passage = str(play["passage"])
            pivot_query = str(play["pivot_query"])
            gold = str(play["ground_truth_status"])
            cert = pc.adjudicate_proof_carrying(passage, pivot_query)
            ver = pc.verify_proof_carrying_certificate(passage, cert)
            if not (
                cert["applicable"]
                and ver["certificate_verified"]
                and ver["authority_valid"]
                and ver["span_hashes_match"]
                and str(cert["verdict"]) == gold
            ):
                raise RuntimeError(
                    f"Canonical Arm 1 bank certification failed on {play['play_id']}"
                )
            quotes = _select_compact_verbatim_quotes(
                passage,
                [str(sp["quote"]) for sp in cert["evidence_spans"]],
            )
            rule_status = VERDICT_TO_RULE_STATUS[gold]
            obj, fmt = _serialize_extraction_json(quotes, rule_status, "none", gold)
            bank.append(
                ExemplarRecord(
                    exemplar_id=str(play["play_id"]),
                    bank_id=ARM_CANONICAL_BASELINE,
                    quad_id=str(play["quad_id"]),
                    passage=passage,
                    pivot_query=pivot_query,
                    passage_sha256=_sha256_text(passage),
                    extraction_json=obj,
                    formatted_json_str=fmt,
                )
            )
    if len(bank) != 96:
        raise RuntimeError(f"Expected 96 canonical N1-N3 exemplars in Arm 1 bank, got {len(bank)}")
    return bank


def load_arm2_bard_deferred_bank(repo_root: Path | None = None) -> list[ExemplarRecord]:
    """Load all 384 verified Tank-deferred Bard trajectories from Mechanism-08 train split."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    train_path = (
        root
        / "experiments"
        / "compactrsi_mechanism_08"
        / "datasets"
        / "bard_deferred_train_96quads.jsonl"
    )
    rows = [
        json.loads(ln)
        for ln in _read_lf_bytes(train_path).decode("utf-8").splitlines()
        if ln.strip()
    ]
    bank: list[ExemplarRecord] = []
    for tr in rows:
        if tr.get("split") != "bard_deferred_train":
            raise RuntimeError(f"Unexpected split in Arm 2 bank: {tr.get('split')!r}")
        if tr["tank_deferral_proof"].get("final_applicable") is not False:
            raise RuntimeError(f"Non-deferred play in Arm 2 bank: {tr['play_id']}")
        if tr["independent_verification"].get("verified_pass") is not True:
            raise RuntimeError(f"Unverified trajectory in Arm 2 bank: {tr['play_id']}")
        passage = str(tr["passage"])
        pivot_query = str(tr["pivot_query"])
        corr = tr["evidence_grounded_correction"]
        gold = str(corr["corrected_verdict"])
        quotes = _select_compact_verbatim_quotes(
            passage,
            [str(sp["quote"]) for sp in corr["cited_spans"]],
        )
        rule_status = VERDICT_TO_RULE_STATUS[gold]
        mod = _bard_modifier_for_trajectory(tr)
        obj, fmt = _serialize_extraction_json(quotes, rule_status, mod, gold)
        bank.append(
            ExemplarRecord(
                exemplar_id=str(tr["play_id"]),
                bank_id=ARM_BARD_TRAJECTORIES,
                quad_id=str(tr["quad_id"]),
                passage=passage,
                pivot_query=pivot_query,
                passage_sha256=_sha256_text(passage),
                extraction_json=obj,
                formatted_json_str=fmt,
            )
        )
    if len(bank) != 384:
        raise RuntimeError(f"Expected 384 Bard train exemplars in Arm 2 bank, got {len(bank)}")
    return bank


def load_eval_panels(repo_root: Path | None = None) -> list[EvalPlayRecord]:
    """Load Panel 1 (`bard_deferred_dev`, 96 plays) and Panel 2 (`Mech-07 P4 N4`, 16 plays)."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    dev_path = (
        root
        / "experiments"
        / "compactrsi_mechanism_08"
        / "datasets"
        / "bard_deferred_dev_24quads.jsonl"
    )
    specs_path = (
        root
        / "experiments"
        / "compactrsi_mechanism_08"
        / "datasets"
        / "bard_deferred_quad_specs_120.json"
    )
    m7_path = (
        root
        / "experiments"
        / "compactrsi_mechanism_07"
        / "tasks"
        / "mech07_prospective_open_world_32quads.json"
    )

    specs_doc = json.loads(_read_lf_bytes(specs_path).decode("utf-8"))
    spec_by_qid = {str(q["quad_id"]): q for q in specs_doc["quads"]}

    dev_rows = [
        json.loads(ln)
        for ln in _read_lf_bytes(dev_path).decode("utf-8").splitlines()
        if ln.strip()
    ]
    plays: list[EvalPlayRecord] = []
    for tr in dev_rows:
        qid = str(tr["quad_id"])
        pid = str(tr["play_id"])
        q_spec = spec_by_qid[qid]
        passage = str(tr["passage"])
        pivot_query = str(tr["pivot_query"])
        corr = tr["evidence_grounded_correction"]
        gold = str(corr["corrected_verdict"])
        quotes = _select_compact_verbatim_quotes(
            passage,
            [str(sp["quote"]) for sp in corr["cited_spans"]],
        )
        mod = _bard_modifier_for_trajectory(tr)
        ref_obj, _ = _serialize_extraction_json(quotes, VERDICT_TO_RULE_STATUS[gold], mod, gold)
        plays.append(
            EvalPlayRecord(
                play_id=pid,
                quad_id=qid,
                panel_id="Panel_1_bard_deferred_dev",
                stratum=str(tr["stratum"]),
                taxonomy_family=str(tr["taxonomy_family"]),
                regime_family=str(tr["regime_family"]),
                variant=str(tr["variant"]),
                side=str(tr["side"]),
                passage=passage,
                pivot_query=pivot_query,
                passage_sha256=_sha256_text(passage),
                gold_verdict=gold,
                canonical_csp_spec=dict(q_spec["canonical_csp_spec"]),
                csp_side_spec=dict(q_spec["play_side_specs"][pid]),
                required_evidence_anchors=tuple(str(sp["quote"]) for sp in corr["cited_spans"]),
                reference_extraction_json=ref_obj,
            )
        )

    m7_quads = json.loads(_read_lf_bytes(m7_path).decode("utf-8"))
    for q in m7_quads:
        if str(q.get("stratum")) != "P4_fresh_N4_free_prose":
            continue
        for p in q["plays"]:
            passage = str(p["passage"])
            pivot_query = str(p["pivot_query"])
            gold = str(p["ground_truth_status"])
            anchors = tuple(str(a) for a in p.get("required_evidence_anchors", []))
            spans = [str(sp["verbatim_text"]) for sp in p["evidence_spans"]]
            # Select base prohibition span + decisive anchor-bearing span(s) for golden sanity ref
            decisive_spans = [
                s for s in spans if any(anc in s for anc in anchors) and s in passage
            ]
            base_spans = [
                s
                for s in spans
                if ("provisionally directed" in s or "early" in s.lower())
                and s in passage
                and s not in decisive_spans
            ]
            ref_quotes = _select_compact_verbatim_quotes(
                passage,
                [*base_spans[:1], *decisive_spans[:2]] if decisive_spans else spans[-2:],
            )
            ref_obj, _ = _serialize_extraction_json(
                ref_quotes,
                VERDICT_TO_RULE_STATUS[gold],
                "unfamiliar_genre_rule",
                gold,
            )
            plays.append(
                EvalPlayRecord(
                    play_id=str(p["play_id"]),
                    quad_id=str(p["quad_id"]),
                    panel_id="Panel_2_mech07_P4_N4_retention",
                    stratum="P4_fresh_N4_free_prose",
                    taxonomy_family="N4_independent_prose",
                    regime_family=str(p["nested_regime"]),
                    variant=str(p["variant"]),
                    side=str(p["side"]),
                    passage=passage,
                    pivot_query=pivot_query,
                    passage_sha256=_sha256_text(passage),
                    gold_verdict=gold,
                    canonical_csp_spec=dict(q["canonical_csp_spec"]),
                    csp_side_spec=dict(p["csp_side_spec"]),
                    required_evidence_anchors=anchors,
                    reference_extraction_json=ref_obj,
                )
            )

    p1_cnt = sum(1 for p in plays if p.panel_id == "Panel_1_bard_deferred_dev")
    p2_cnt = sum(1 for p in plays if p.panel_id == "Panel_2_mech07_P4_N4_retention")
    if p1_cnt != 96 or p2_cnt != 16:
        raise RuntimeError(f"Expected 96 Panel 1 + 16 Panel 2 plays, got {p1_cnt} + {p2_cnt}")
    return plays


class SurfaceBM25Retriever:
    """Strictly unsupervised Okapi BM25 retriever over raw `(passage + pivot_query)` surface text.

    Zero access to gold labels, verdicts, strata, taxonomy families, or quad metadata.
    Deduplicates top-k exemplars purely by surface token-set Jaccard (`< 0.80`).
    """

    def __init__(
        self,
        surface_docs: Sequence[tuple[str, str]],
        *,
        k1: float = BM25_K1,
        b: float = BM25_B,
        dedup_jaccard_max: float = BM25_DEDUP_JACCARD_MAX,
    ) -> None:
        if not surface_docs:
            raise ValueError("SurfaceBM25Retriever requires at least one document")
        self.k1 = float(k1)
        self.b = float(b)
        self.dedup_jaccard_max = float(dedup_jaccard_max)
        self.doc_ids: list[str] = []
        self.doc_tfs: list[Counter[str]] = []
        self.doc_sets: list[frozenset[str]] = []
        self.doc_lens: list[int] = []
        df: Counter[str] = Counter()

        for doc_id, raw_surface in surface_docs:
            toks = _tokenize_surface(raw_surface)
            tf = Counter(toks)
            self.doc_ids.append(str(doc_id))
            self.doc_tfs.append(tf)
            self.doc_sets.append(frozenset(tf.keys()))
            self.doc_lens.append(len(toks))
            for term in tf:
                df[term] += 1

        self.n_docs = len(self.doc_ids)
        self.avgdl = sum(self.doc_lens) / max(1, self.n_docs)
        self.idf: dict[str, float] = {
            term: math.log(1.0 + (self.n_docs - freq + 0.5) / (freq + 0.5))
            for term, freq in df.items()
        }

    def retrieve(self, query_surface_text: str, *, k: int = EXEMPLAR_K) -> list[tuple[str, float]]:
        q_toks = _tokenize_surface(query_surface_text)
        scored: list[tuple[float, str, int]] = []
        for idx, (doc_id, tf, dl) in enumerate(zip(self.doc_ids, self.doc_tfs, self.doc_lens)):
            score = 0.0
            denom_norm = self.k1 * (1.0 - self.b + self.b * (dl / max(1e-9, self.avgdl)))
            for term in q_toks:
                f = tf.get(term, 0)
                if f <= 0:
                    continue
                idf = self.idf.get(term, 0.0)
                score += idf * ((f * (self.k1 + 1.0)) / (f + denom_norm))
            scored.append((score, doc_id, idx))

        scored.sort(key=lambda item: (-item[0], item[1]))
        picked: list[tuple[str, float]] = []
        picked_sets: list[frozenset[str]] = []
        for score, doc_id, idx in scored:
            dset = self.doc_sets[idx]
            if any(_token_jaccard(dset, prev) >= self.dedup_jaccard_max for prev in picked_sets):
                continue
            picked.append((doc_id, round(float(score), 6)))
            picked_sets.append(dset)
            if len(picked) >= k:
                break
        if len(picked) < k:
            for score, doc_id, _ in scored:
                if any(doc_id == p[0] for p in picked):
                    continue
                picked.append((doc_id, round(float(score), 6)))
                if len(picked) >= k:
                    break
        return picked


def format_chat_prompt_nanbeige(system_prompt: str, user_prompt: str) -> str:
    """Exact Nanbeige 4.2-3B `enable_thinking=False` chat template (matches tokenizer verbatim)."""
    return (
        f"<|im_start|>system\n{system_prompt}<|im_end|>\n"
        f"<|im_start|>user\n{user_prompt}<|im_end|>\n"
        "<|im_start|>assistant\n<think>\n\n</think>\n\n"
    )


def format_exemplar_block(idx: int, ex: ExemplarRecord) -> str:
    return (
        f"Example {idx}:\n"
        f"Passage:\n{ex.passage}\n"
        f"Target Prohibition: {ex.pivot_query}\n"
        f"Extraction JSON:\n{ex.formatted_json_str}"
    )


def build_user_prompt(
    eval_play: EvalPlayRecord,
    exemplars: Sequence[ExemplarRecord],
) -> str:
    parts: list[str] = []
    if exemplars:
        parts.append("Reference Verified Extractions (same JSON schema):")
        for idx, ex in enumerate(exemplars, start=1):
            parts.append(format_exemplar_block(idx, ex))
        parts.append("Now extract for the Target Case below.")
    parts.append(
        f"Target Case:\n"
        f"Passage:\n{eval_play.passage}\n"
        f"Target Prohibition: {eval_play.pivot_query}\n"
        "Respond ONLY with the single JSON object:"
    )
    return "\n\n".join(parts)


@dataclass(frozen=True)
class PreparedPromptSpec:
    arm_id: str
    play_id: str
    quad_id: str
    panel_id: str
    stratum: str
    taxonomy_family: str
    retrieved_exemplar_ids: tuple[str, ...]
    retrieved_bm25_scores: tuple[float, ...]
    user_prompt: str
    full_chat_prompt: str
    prompt_chars: int
    estimated_tokens_cpu: int
    prompt_sha256: str


def build_all_arm_prompts(
    eval_plays: Sequence[EvalPlayRecord],
    arm1_bank: Sequence[ExemplarRecord],
    arm2_bank: Sequence[ExemplarRecord],
) -> dict[str, list[PreparedPromptSpec]]:
    """Build all 336 frozen prompts (112 plays x 3 arms) using surface-only BM25."""
    arm1_by_id = {ex.exemplar_id: ex for ex in arm1_bank}
    arm2_by_id = {ex.exemplar_id: ex for ex in arm2_bank}

    # Strictly surface-only documents passed to BM25 (ZERO labels/strata/verdicts!)
    ret_arm1 = SurfaceBM25Retriever(
        [(ex.exemplar_id, f"{ex.passage}\n{ex.pivot_query}") for ex in arm1_bank]
    )
    ret_arm2 = SurfaceBM25Retriever(
        [(ex.exemplar_id, f"{ex.passage}\n{ex.pivot_query}") for ex in arm2_bank]
    )

    out: dict[str, list[PreparedPromptSpec]] = {arm: [] for arm in LIVE_ARMS}
    for play in eval_plays:
        surface_query = f"{play.passage}\n{play.pivot_query}"
        for arm_id in LIVE_ARMS:
            if arm_id == ARM_ZERO_SHOT:
                ex_list: list[ExemplarRecord] = []
                ex_ids: tuple[str, ...] = ()
                ex_scores: tuple[float, ...] = ()
            elif arm_id == ARM_CANONICAL_BASELINE:
                hits = ret_arm1.retrieve(surface_query, k=EXEMPLAR_K)
                ex_ids = tuple(h[0] for h in hits)
                ex_scores = tuple(h[1] for h in hits)
                ex_list = [arm1_by_id[eid] for eid in ex_ids]
            elif arm_id == ARM_BARD_TRAJECTORIES:
                hits = ret_arm2.retrieve(surface_query, k=EXEMPLAR_K)
                ex_ids = tuple(h[0] for h in hits)
                ex_scores = tuple(h[1] for h in hits)
                ex_list = [arm2_by_id[eid] for eid in ex_ids]
            else:
                raise ValueError(f"Unknown arm_id: {arm_id!r}")

            user_prompt = build_user_prompt(play, ex_list)
            full_chat = format_chat_prompt_nanbeige(FROZEN_SYSTEM_PROMPT, user_prompt)
            out[arm_id].append(
                PreparedPromptSpec(
                    arm_id=arm_id,
                    play_id=play.play_id,
                    quad_id=play.quad_id,
                    panel_id=play.panel_id,
                    stratum=play.stratum,
                    taxonomy_family=play.taxonomy_family,
                    retrieved_exemplar_ids=ex_ids,
                    retrieved_bm25_scores=ex_scores,
                    user_prompt=user_prompt,
                    full_chat_prompt=full_chat,
                    prompt_chars=len(full_chat),
                    estimated_tokens_cpu=estimate_tokens_cpu(full_chat),
                    prompt_sha256=_sha256_text(full_chat),
                )
            )
    return out


def audit_prompt_budget_matching(
    prompts_by_arm: Mapping[str, Sequence[PreparedPromptSpec]],
    *,
    tokenizer_len_fn: Callable[[str], int] | None = None,
    max_rel_delta: float = PROMPT_BUDGET_MAX_REL_DELTA,
) -> dict[str, Any]:
    """Audit exact prompt-token & character budget matching between Arm 1 and Arm 2 (`<= 5.0%`)."""
    stats_by_arm: dict[str, dict[str, Any]] = {}
    for arm_id in LIVE_ARMS:
        specs = prompts_by_arm[arm_id]
        chars = [s.prompt_chars for s in specs]
        est_toks = [s.estimated_tokens_cpu for s in specs]
        entry: dict[str, Any] = {
            "n_prompts": len(specs),
            "mean_chars": round(sum(chars) / len(chars), 3),
            "min_chars": min(chars),
            "max_chars": max(chars),
            "mean_estimated_tokens_cpu": round(sum(est_toks) / len(est_toks), 3),
            "min_estimated_tokens_cpu": min(est_toks),
            "max_estimated_tokens_cpu": max(est_toks),
        }
        if tokenizer_len_fn is not None:
            exact_toks = [int(tokenizer_len_fn(s.full_chat_prompt)) for s in specs]
            entry["mean_exact_tokenizer_tokens"] = round(sum(exact_toks) / len(exact_toks), 3)
            entry["min_exact_tokenizer_tokens"] = min(exact_toks)
            entry["max_exact_tokenizer_tokens"] = max(exact_toks)
            entry["total_exact_tokenizer_tokens"] = sum(exact_toks)
        stats_by_arm[arm_id] = entry

    a1 = stats_by_arm[ARM_CANONICAL_BASELINE]
    a2 = stats_by_arm[ARM_BARD_TRAJECTORIES]
    rel_delta_chars = abs(a2["mean_chars"] - a1["mean_chars"]) / min(
        a1["mean_chars"], a2["mean_chars"]
    )
    rel_delta_cpu = abs(
        a2["mean_estimated_tokens_cpu"] - a1["mean_estimated_tokens_cpu"]
    ) / min(a1["mean_estimated_tokens_cpu"], a2["mean_estimated_tokens_cpu"])

    result: dict[str, Any] = {
        "max_allowed_relative_delta": max_rel_delta,
        "arm1_vs_arm2_rel_delta_chars": round(rel_delta_chars, 6),
        "arm1_vs_arm2_rel_delta_estimated_tokens_cpu": round(rel_delta_cpu, 6),
        "cpu_budget_matched": bool(rel_delta_cpu <= max_rel_delta),
        "by_arm": stats_by_arm,
    }
    if tokenizer_len_fn is not None:
        rel_delta_tok = abs(
            a2["mean_exact_tokenizer_tokens"] - a1["mean_exact_tokenizer_tokens"]
        ) / min(a1["mean_exact_tokenizer_tokens"], a2["mean_exact_tokenizer_tokens"])
        result["arm1_vs_arm2_rel_delta_exact_tokenizer_tokens"] = round(rel_delta_tok, 6)
        result["exact_tokenizer_budget_matched"] = bool(rel_delta_tok <= max_rel_delta)
        result["prompt_budget_matched"] = bool(
            rel_delta_tok <= max_rel_delta and rel_delta_cpu <= max_rel_delta
        )
    else:
        result["arm1_vs_arm2_rel_delta_exact_tokenizer_tokens"] = None
        result["exact_tokenizer_budget_matched"] = None
        result["prompt_budget_matched"] = bool(rel_delta_cpu <= max_rel_delta)
    return result


def compute_prompts_manifest_sha256(
    prompts_by_arm: Mapping[str, Sequence[PreparedPromptSpec]],
) -> str:
    payload = {
        "system_prompt_sha256": _sha256_text(FROZEN_SYSTEM_PROMPT),
        "arms": {
            arm_id: [
                {
                    "play_id": s.play_id,
                    "retrieved_exemplar_ids": list(s.retrieved_exemplar_ids),
                    "prompt_sha256": s.prompt_sha256,
                }
                for s in prompts_by_arm[arm_id]
            ]
            for arm_id in LIVE_ARMS
        },
    }
    return _sha256_canonical(payload)
