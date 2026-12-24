"""WJA-01: West Judgment Admission — opt-in paired-judgment qualification gate.

Extends RLEA-01 (`docs/rl_environment_admission.md`) and CLV-01
(`paper/claim_level_verdicts.md`) with exact measurement-invariance accounting
for paired comparisons, motivated by (not empirically validated on) the
Distillfall R7 swapped-order audit (`patrickdugan/Distillfall@4c9ddb1`).

Key guarantees and boundaries:
- Exact integer/rational arithmetic (`fractions.Fraction`) for all paired counts,
  identities, rates, Brier uncertainty decompositions, McNemar/sign tests,
  Holm-Bonferroni adjustments, and outward Clopper-Pearson brackets.
- Canonical answer identities are strictly separated from presentation slot
  labels (`A`/`B`) via explicit invertible presentation transformations.
- Human disagreement is preserved as uncertainty (never forced into adjudicated
  binary gold or SFT imitation targets).
- Human preference agreement is strictly separated from objective truth /
  semantic correctness, and high-confidence wrong judgments are reported
  separately for each lane.
- Training export requires BOTH correctness AND consistency gates (non-compensating)
  plus manifest lint passage on explicitly registered `train` roots.
- Caller-attested provenance fields (`independent_of_candidate`,
  `independent_of_judge`, `rights_cleared`) are validated as explicit attestations,
  never machine-verified proofs of external origin or rights clearance.
- Cross-references PR #148 (`confirm.py` vs `preflight.py` phase separation)
  without modifying PR #148 semantics or reopening historical confirmation cohorts.
- No model is executed by this module.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from fractions import Fraction as Q
from typing import Any, Mapping, Sequence

from .evaluation_claim_verdicts import claim_report, record as claim_record
from .evaluation_finite_sample import (
    binomial_two_sided,
    clopper_pearson_bracket,
    exact_mcnemar,
    holm_adjust,
)

SCHEMA_VERSION = "EvalMath/west-judgment-admission/v1"
MANIFEST_SCHEMA = "EvalMath/west-judgment-manifest/v1"
LINT_SCHEMA = "EvalMath/west-judgment-lint/v1"
CONTRAST_SCHEMA = "EvalMath/west-judgment-contrast/v1"
EXPORT_SCHEMA = "EvalMath/west-judgment-export/v1"
PR148_CONFIRM_INPUT_SCHEMA = "EvalMath/mechinterp-confirmation-input/v1"

DECISION_ABSTAIN = "ABSTAIN"
DECISION_INVALID = "INVALID"
DECISION_MISSING = "MISSING"
VALID_RAW_CHOICES = ("A", "B", DECISION_ABSTAIN, DECISION_INVALID, DECISION_MISSING)

ORIENTATION_FORWARD = "forward"
ORIENTATION_SWAPPED = "swapped"
VALID_ORIENTATIONS = (ORIENTATION_FORWARD, ORIENTATION_SWAPPED)

REFERENCE_TRUTH = "objective_truth"
REFERENCE_HUMAN = "human_preference"
REFERENCE_UNLABELED = "unlabeled"
VALID_REFERENCE_KINDS = (REFERENCE_TRUTH, REFERENCE_HUMAN, REFERENCE_UNLABELED)

FORBIDDEN_GOLD_ORIGINS = frozenset(
    {
        "model_self_agreement",
        "same_family_judge",
        "shared_rubric_judge",
        "uce_concept_tag",
        "unverified",
        "self_reported_allocation",
    }
)

TRAIN_ELIGIBLE_SPLITS = frozenset({"train"})
SEALED_SPLITS = frozenset({"confirm", "sealed_confirm", "test", "retired"})
DEV_SPLITS = frozenset({"dev", "val", "validation", "pilot", "calibration"})

DEFAULT_ALPHA = Q(1, 20)
DEFAULT_HIGH_CONF_THRESHOLD = Q(4, 5)
DEFAULT_CP_BITS = 18
DEFAULT_MAX_LENGTH_RATIO = Q(5, 1)

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("hf_token", re.compile(r"\bhf_[A-Za-z0-9]{20,}\b")),
    ("openai_sk", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("github_pat", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("aws_akia", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private_key_pem", re.compile(r"BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY")),
)
_LOCAL_PATH_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"C:\\Users\\[A-Za-z0-9._-]+", re.IGNORECASE),
    re.compile(r"C:/Users/[A-Za-z0-9._-]+", re.IGNORECASE),
    re.compile(r"/home/[A-Za-z0-9._-]+/"),
)


# ---------------------------------------------------------------------------
# Strict exact-value helpers
# ---------------------------------------------------------------------------


def canonical_json(value: Any) -> str:
    """Deterministic canonical JSON serialization (rejects NaN/Inf)."""
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def sha256_text(text: str) -> str:
    """Full lowercase SHA-256 hex digest of UTF-8 text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_canonical(value: Any) -> str:
    """Full lowercase SHA-256 hex digest of canonical JSON."""
    return sha256_text(canonical_json(value))


def _req_str(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value.strip()


def _opt_str(value: object, field_name: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be None or a non-empty string")
    return value.strip()


def _req_bool(value: object, field_name: str) -> bool:
    if type(value) is not bool:
        raise ValueError(f"{field_name} must be an explicit bool")
    return value


def _req_nonneg_int(value: object, field_name: str) -> int:
    if type(value) is not int or value < 0:
        raise ValueError(f"{field_name} must be a non-negative int")
    return value


def _req_pos_int(value: object, field_name: str) -> int:
    if type(value) is not int or value < 1:
        raise ValueError(f"{field_name} must be an int >= 1")
    return value


def parse_exact_rational(
    value: object,
    field_name: str,
    *,
    minimum: Q | None = Q(0),
    maximum: Q | None = Q(1),
    strict_min: bool = False,
    strict_max: bool = False,
) -> Q:
    """Parse an exact rational from Fraction, int, or decimal/rational string (rejects bool/float)."""
    if isinstance(value, bool) or not isinstance(value, (Q, int, str)):
        raise ValueError(f"{field_name} must be Fraction, int, or rational/decimal string")
    try:
        q = Q(value)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError(f"{field_name} is not a valid rational") from exc
    if minimum is not None:
        if strict_min and not (q > minimum):
            raise ValueError(f"{field_name} must be > {minimum}")
        if not strict_min and not (q >= minimum):
            raise ValueError(f"{field_name} must be >= {minimum}")
    if maximum is not None:
        if strict_max and not (q < maximum):
            raise ValueError(f"{field_name} must be < {maximum}")
        if not strict_max and not (q <= maximum):
            raise ValueError(f"{field_name} must be <= {maximum}")
    return q


def _fmt_q(value: Q | None) -> str | None:
    return None if value is None else str(value)


def _fmt_float(value: Q | None, digits: int = 6) -> float | None:
    return None if value is None else round(float(value), digits)


def _rate(num: int, den: int) -> Q | None:
    return None if den == 0 else Q(num, den)


def _cp_summary(k: int, n: int, alpha: Q, bits: int = DEFAULT_CP_BITS) -> dict[str, Any] | None:
    if n == 0:
        return None
    br = clopper_pearson_bracket(k, n, alpha, bits=bits)
    return {
        "k": k,
        "n": n,
        "point": str(Q(k, n)),
        "point_float": round(float(Q(k, n)), 6),
        "lower_outward": str(br["lower_outward"]),
        "upper_outward": str(br["upper_outward"]),
        "lower_float": round(float(br["lower_outward"]), 6),
        "upper_float": round(float(br["upper_outward"]), 6),
        "resolution": str(br["resolution"]),
        "alpha": str(alpha),
        "method": "exact_outward_clopper_pearson_root_iid",
    }


def exact_sign_test_one_and_two_sided(pos: int, neg: int, *, direction: str = "greater") -> tuple[Q, Q]:
    """Exact binomial sign-test (one_sided, two_sided) over nonzero paired root differences."""
    if direction not in ("greater", "less"):
        raise ValueError("direction must be 'greater' or 'less'")
    _req_nonneg_int(pos, "pos")
    _req_nonneg_int(neg, "neg")
    n_nz = pos + neg
    if n_nz == 0:
        return Q(1), Q(1)
    denom = 2**n_nz
    fav = pos if direction == "greater" else neg
    p_one = Q(sum(math.comb(n_nz, j) for j in range(fav, n_nz + 1)), denom)
    p_two = binomial_two_sided(pos, n_nz)
    return p_one, p_two


def holm_adjust_family(p_values: Sequence[Q], *, family_size: int | None = None) -> list[Q]:
    """Exact step-down Holm-Bonferroni adjustment, conservatively padded to `family_size`."""
    if not p_values:
        raise ValueError("p_values must be non-empty")
    vals = [parse_exact_rational(p, "p_value", minimum=Q(0), maximum=Q(1)) for p in p_values]
    m = len(vals) if family_size is None else _req_pos_int(family_size, "family_size")
    if m < len(vals):
        raise ValueError("family_size cannot be smaller than len(p_values)")
    if m == len(vals):
        return holm_adjust(vals)
    order = sorted(range(len(vals)), key=lambda i: (vals[i], i))
    out = [Q(0)] * len(vals)
    running = Q(0)
    for j, idx in enumerate(order):
        running = min(Q(1), max(running, (m - j) * vals[idx]))
        out[idx] = running
    return out


def _quantile_sorted(vals: Sequence[float], q: float) -> float:
    pos = q * (len(vals) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(vals) - 1)
    return vals[lo] + (vals[hi] - vals[lo]) * (pos - lo)


def deterministic_paired_bootstrap_ci(
    deltas: Sequence[Q],
    alpha: Q,
    *,
    seed: int = 20261224,
    resamples: int = 4000,
) -> dict[str, Any] | None:
    """Deterministic seeded percentile bootstrap CI over root-level paired deltas.

    Explicitly approximate (distinct from exact rational Clopper-Pearson brackets).
    """
    if not deltas:
        return None
    _req_pos_int(resamples, "resamples")
    parse_exact_rational(alpha, "alpha", minimum=Q(0), maximum=Q(1), strict_min=True, strict_max=True)
    n = len(deltas)
    f_deltas = [float(d) for d in deltas]
    if all(x == f_deltas[0] for x in f_deltas):
        v = round(f_deltas[0], 6)
        return {
            "lower_float": v,
            "upper_float": v,
            "alpha": str(alpha),
            "resamples": resamples,
            "seed": seed,
            "method": "deterministic_root_bootstrap_approx",
        }
    rng = random.Random(seed)
    means = []
    for _ in range(resamples):
        s = 0.0
        for _ in range(n):
            s += f_deltas[rng.randrange(n)]
        means.append(s / n)
    means.sort()
    half = float(alpha) / 2.0
    return {
        "lower_float": round(_quantile_sorted(means, half), 6),
        "upper_float": round(_quantile_sorted(means, 1.0 - half), 6),
        "alpha": str(alpha),
        "resamples": resamples,
        "seed": seed,
        "method": "deterministic_root_bootstrap_approx",
    }


# ---------------------------------------------------------------------------
# Canonical data model
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class CanonicalAnswer:
    """Canonical underlying answer identity (independent of display slot A/B)."""

    answer_id: str
    content_sha256: str | None = None
    char_length: int | None = None
    format_tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        aid = _req_str(self.answer_id, "answer_id")
        if aid in (DECISION_ABSTAIN, DECISION_INVALID, DECISION_MISSING):
            raise ValueError(f"answer_id cannot collide with reserved decision state: {aid}")
        object.__setattr__(self, "answer_id", aid)
        if self.content_sha256 is not None:
            h = _req_str(self.content_sha256, "content_sha256").lower()
            if not _SHA256_RE.fullmatch(h):
                raise ValueError("content_sha256 must be a 64-char lowercase hex SHA-256")
            object.__setattr__(self, "content_sha256", h)
        if self.char_length is not None:
            _req_nonneg_int(self.char_length, "char_length")
        tags = tuple(_req_str(t, "format_tag") for t in self.format_tags)
        object.__setattr__(self, "format_tags", tags)

    def to_dict(self) -> dict[str, Any]:
        return {
            "answer_id": self.answer_id,
            "content_sha256": self.content_sha256,
            "char_length": self.char_length,
            "format_tags": list(self.format_tags),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> CanonicalAnswer:
        return cls(
            answer_id=data["answer_id"],
            content_sha256=data.get("content_sha256"),
            char_length=data.get("char_length"),
            format_tags=tuple(data.get("format_tags") or ()),
        )


@dataclass(frozen=True)
class PresentationTransform:
    """Invertible presentation transformation mapping canonical answers to display slots A/B."""

    presentation_id: str
    orientation: str
    slot_map: Mapping[str, str]
    system_sha256: str | None = None
    prompt_sha256: str | None = None
    template_id: str | None = None
    output_schema_id: str | None = None
    abstain_allowed: bool = True
    slot_content_sha256: Mapping[str, str] | None = None
    decoding_params: Mapping[str, Any] | None = None
    display_labels: tuple[str, str] = ("A", "B")

    def __post_init__(self) -> None:
        pid = _req_str(self.presentation_id, "presentation_id")
        object.__setattr__(self, "presentation_id", pid)
        if self.orientation not in VALID_ORIENTATIONS:
            raise ValueError(f"orientation must be in {VALID_ORIENTATIONS}")
        if not isinstance(self.slot_map, Mapping) or set(self.slot_map.keys()) != {"A", "B"}:
            raise ValueError("slot_map must map exactly display slots {'A', 'B'} to canonical answer IDs")
        a_id = _req_str(self.slot_map["A"], "slot_map['A']")
        b_id = _req_str(self.slot_map["B"], "slot_map['B']")
        if a_id == b_id:
            raise ValueError("slot_map must be injective (distinct canonical answer IDs for A and B)")
        object.__setattr__(self, "slot_map", {"A": a_id, "B": b_id})
        for field_name in ("system_sha256", "prompt_sha256"):
            val = getattr(self, field_name)
            if val is not None:
                h = _req_str(val, field_name).lower()
                if not _SHA256_RE.fullmatch(h):
                    raise ValueError(f"{field_name} must be a 64-char lowercase hex SHA-256")
                object.__setattr__(self, field_name, h)
        object.__setattr__(self, "template_id", _opt_str(self.template_id, "template_id"))
        object.__setattr__(self, "output_schema_id", _opt_str(self.output_schema_id, "output_schema_id"))
        _req_bool(self.abstain_allowed, "abstain_allowed")
        if self.slot_content_sha256 is not None:
            if not isinstance(self.slot_content_sha256, Mapping) or set(self.slot_content_sha256.keys()) != {"A", "B"}:
                raise ValueError("slot_content_sha256 must map exactly {'A', 'B'}")
            clean_slot_sha = {}
            for k in ("A", "B"):
                h = _req_str(self.slot_content_sha256[k], f"slot_content_sha256[{k}]").lower()
                if not _SHA256_RE.fullmatch(h):
                    raise ValueError(f"slot_content_sha256[{k}] must be 64-char lowercase hex")
                clean_slot_sha[k] = h
            object.__setattr__(self, "slot_content_sha256", clean_slot_sha)
        if self.decoding_params is not None:
            if not isinstance(self.decoding_params, Mapping):
                raise ValueError("decoding_params must be a mapping or None")
            object.__setattr__(self, "decoding_params", dict(self.decoding_params))
        if len(self.display_labels) != 2 or self.display_labels[0] == self.display_labels[1]:
            raise ValueError("display_labels must be a 2-tuple of distinct labels")
        object.__setattr__(
            self,
            "display_labels",
            (_req_str(self.display_labels[0], "display_labels[0]"), _req_str(self.display_labels[1], "display_labels[1]")),
        )

    def invert_slot(self, raw_slot: str) -> str:
        """Invert display slot choice ('A' or 'B') back to canonical answer identity."""
        if raw_slot not in ("A", "B"):
            raise ValueError(f"cannot invert non-slot choice: {raw_slot}")
        return self.slot_map[raw_slot]

    def slot_for_canonical(self, answer_id: str) -> str:
        """Forward map from canonical answer identity to display slot ('A' or 'B')."""
        if answer_id == self.slot_map["A"]:
            return "A"
        if answer_id == self.slot_map["B"]:
            return "B"
        raise ValueError(f"canonical answer_id {answer_id!r} not in presentation slot_map")

    def to_dict(self) -> dict[str, Any]:
        return {
            "presentation_id": self.presentation_id,
            "orientation": self.orientation,
            "slot_map": dict(self.slot_map),
            "system_sha256": self.system_sha256,
            "prompt_sha256": self.prompt_sha256,
            "template_id": self.template_id,
            "output_schema_id": self.output_schema_id,
            "abstain_allowed": self.abstain_allowed,
            "slot_content_sha256": None if self.slot_content_sha256 is None else dict(self.slot_content_sha256),
            "decoding_params": None if self.decoding_params is None else dict(self.decoding_params),
            "display_labels": list(self.display_labels),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> PresentationTransform:
        return cls(
            presentation_id=data["presentation_id"],
            orientation=data["orientation"],
            slot_map=data["slot_map"],
            system_sha256=data.get("system_sha256"),
            prompt_sha256=data.get("prompt_sha256"),
            template_id=data.get("template_id"),
            output_schema_id=data.get("output_schema_id"),
            abstain_allowed=data.get("abstain_allowed", True),
            slot_content_sha256=data.get("slot_content_sha256"),
            decoding_params=data.get("decoding_params"),
            display_labels=tuple(data.get("display_labels") or ("A", "B")),
        )


@dataclass(frozen=True)
class GoldProvenance:
    """Explicit reference provenance metadata (caller-attested, never self-certifying)."""

    reference_kind: str
    source_id: str
    gold_origin: str
    independent_of_candidate: bool
    independent_of_judge: bool
    rights_cleared: bool
    judge_family: str | None = None
    gold_judge_family: str | None = None
    source_sha256: str | None = None
    certification_flags: Mapping[str, bool] | None = None
    attestation_note: str = "caller_attested_not_machine_verified"

    def __post_init__(self) -> None:
        if self.reference_kind not in VALID_REFERENCE_KINDS:
            raise ValueError(f"reference_kind must be in {VALID_REFERENCE_KINDS}")
        object.__setattr__(self, "source_id", _req_str(self.source_id, "source_id"))
        object.__setattr__(self, "gold_origin", _req_str(self.gold_origin, "gold_origin"))
        _req_bool(self.independent_of_candidate, "independent_of_candidate")
        _req_bool(self.independent_of_judge, "independent_of_judge")
        _req_bool(self.rights_cleared, "rights_cleared")
        object.__setattr__(self, "judge_family", _opt_str(self.judge_family, "judge_family"))
        object.__setattr__(self, "gold_judge_family", _opt_str(self.gold_judge_family, "gold_judge_family"))
        if self.source_sha256 is not None:
            h = _req_str(self.source_sha256, "source_sha256").lower()
            if not _SHA256_RE.fullmatch(h):
                raise ValueError("source_sha256 must be 64-char lowercase hex")
            object.__setattr__(self, "source_sha256", h)
        if self.certification_flags is not None:
            if not isinstance(self.certification_flags, Mapping):
                raise ValueError("certification_flags must be a mapping or None")
            clean_flags = {
                _req_str(k, "certification_flag_key"): _req_bool(v, f"certification_flags[{k}]")
                for k, v in self.certification_flags.items()
            }
            object.__setattr__(self, "certification_flags", clean_flags)
        object.__setattr__(self, "attestation_note", _req_str(self.attestation_note, "attestation_note"))

    def to_dict(self) -> dict[str, Any]:
        return {
            "reference_kind": self.reference_kind,
            "source_id": self.source_id,
            "gold_origin": self.gold_origin,
            "independent_of_candidate": self.independent_of_candidate,
            "independent_of_judge": self.independent_of_judge,
            "rights_cleared": self.rights_cleared,
            "judge_family": self.judge_family,
            "gold_judge_family": self.gold_judge_family,
            "source_sha256": self.source_sha256,
            "certification_flags": None if self.certification_flags is None else dict(self.certification_flags),
            "attestation_note": self.attestation_note,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> GoldProvenance:
        return cls(
            reference_kind=data["reference_kind"],
            source_id=data["source_id"],
            gold_origin=data["gold_origin"],
            independent_of_candidate=data["independent_of_candidate"],
            independent_of_judge=data["independent_of_judge"],
            rights_cleared=data["rights_cleared"],
            judge_family=data.get("judge_family"),
            gold_judge_family=data.get("gold_judge_family"),
            source_sha256=data.get("source_sha256"),
            certification_flags=data.get("certification_flags"),
            attestation_note=data.get("attestation_note", "caller_attested_not_machine_verified"),
        )


@dataclass(frozen=True)
class ReferenceLabel:
    """Reference label separating objective truth from human preference & uncertainty."""

    reference_kind: str
    provenance: GoldProvenance
    gold_answer_id: str | None = None
    human_votes: Mapping[str, int] | None = None
    human_disagreement: bool | None = None

    def __post_init__(self) -> None:
        if self.reference_kind not in VALID_REFERENCE_KINDS:
            raise ValueError(f"reference_kind must be in {VALID_REFERENCE_KINDS}")
        if self.provenance.reference_kind != self.reference_kind:
            raise ValueError("ReferenceLabel.reference_kind must match GoldProvenance.reference_kind")
        if self.gold_answer_id is not None:
            gid = _req_str(self.gold_answer_id, "gold_answer_id")
            if gid in (DECISION_INVALID, DECISION_MISSING):
                raise ValueError(f"gold_answer_id cannot be {gid}")
            object.__setattr__(self, "gold_answer_id", gid)
        if self.human_disagreement is not None:
            _req_bool(self.human_disagreement, "human_disagreement")
        if self.human_votes is not None:
            if not isinstance(self.human_votes, Mapping) or not self.human_votes:
                raise ValueError("human_votes must be a non-empty mapping or None")
            clean_votes: dict[str, int] = {}
            total = 0
            for k, v in self.human_votes.items():
                key = _req_str(k, "human_votes key")
                cnt = _req_nonneg_int(v, f"human_votes[{key}]")
                clean_votes[key] = cnt
                total += cnt
            if total == 0:
                raise ValueError("human_votes must have positive total vote count")
            object.__setattr__(self, "human_votes", clean_votes)
        if self.reference_kind == REFERENCE_UNLABELED and (self.gold_answer_id is not None or self.human_votes is not None):
            raise ValueError("unlabeled reference cannot specify gold_answer_id or human_votes")
        if self.reference_kind == REFERENCE_TRUTH and self.gold_answer_id is None:
            raise ValueError("objective_truth reference requires an explicit gold_answer_id")
        if self.human_votes is not None and self.gold_answer_id is not None:
            pos_keys = [k for k, v in self.human_votes.items() if v > 0]
            if len(pos_keys) == 1 and pos_keys[0] != self.gold_answer_id:
                raise ValueError(
                    f"unanimous human_votes winner {pos_keys[0]!r} contradicts gold_answer_id {self.gold_answer_id!r}"
                )

    @property
    def is_human_disputed(self) -> bool:
        """True iff human preference exhibits disagreement (treated as uncertainty, never forced gold)."""
        if self.reference_kind != REFERENCE_HUMAN:
            return False
        if self.human_disagreement is True:
            return True
        if self.human_votes is not None:
            positive_options = [k for k, v in self.human_votes.items() if v > 0]
            if len(positive_options) > 1:
                return True
        if self.gold_answer_id is None and self.human_votes is None:
            return True
        return False

    @property
    def hard_reference_id(self) -> str | None:
        """Canonical hard reference ONLY for objective truth or unanimous human preference."""
        if self.reference_kind == REFERENCE_UNLABELED:
            return None
        if self.reference_kind == REFERENCE_TRUTH:
            return self.gold_answer_id
        if self.is_human_disputed:
            return None
        if self.gold_answer_id is not None:
            return self.gold_answer_id
        if self.human_votes is not None:
            winners = [k for k, v in self.human_votes.items() if v > 0]
            if len(winners) == 1:
                return winners[0]
        return None

    def human_distribution(self, c0: str, c1: str) -> dict[str, Q] | None:
        """Exact rational empirical human distribution over {c0, c1, ABSTAIN}."""
        if self.reference_kind != REFERENCE_HUMAN:
            return None
        if self.human_votes is not None:
            allowed = {c0, c1, DECISION_ABSTAIN}
            extra = set(self.human_votes.keys()) - allowed
            if extra:
                raise ValueError(f"human_votes contains unknown canonical keys: {sorted(extra)}")
            total = sum(self.human_votes.values())
            return {
                c0: Q(self.human_votes.get(c0, 0), total),
                c1: Q(self.human_votes.get(c1, 0), total),
                DECISION_ABSTAIN: Q(self.human_votes.get(DECISION_ABSTAIN, 0), total),
            }
        if not self.is_human_disputed and self.gold_answer_id in (c0, c1, DECISION_ABSTAIN):
            return {
                c0: Q(1 if self.gold_answer_id == c0 else 0),
                c1: Q(1 if self.gold_answer_id == c1 else 0),
                DECISION_ABSTAIN: Q(1 if self.gold_answer_id == DECISION_ABSTAIN else 0),
            }
        return None

    def to_dict(self) -> dict[str, Any]:
        return {
            "reference_kind": self.reference_kind,
            "gold_answer_id": self.gold_answer_id,
            "human_votes": None if self.human_votes is None else dict(self.human_votes),
            "human_disagreement": self.human_disagreement,
            "provenance": self.provenance.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ReferenceLabel:
        return cls(
            reference_kind=data["reference_kind"],
            provenance=GoldProvenance.from_dict(data["provenance"]),
            gold_answer_id=data.get("gold_answer_id"),
            human_votes=data.get("human_votes"),
            human_disagreement=data.get("human_disagreement"),
        )


@dataclass(frozen=True)
class PresentationObservation:
    """Single observed (or explicitly missing/abstain/invalid) judge output on one presentation."""

    transform: PresentationTransform
    raw_choice: str
    confidence: Q | None = None
    explicit_probs: Mapping[str, Q] | None = None
    invalid_reason: str | None = None
    abstain_reason: str | None = None
    raw_metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.raw_choice not in VALID_RAW_CHOICES:
            raise ValueError(f"raw_choice must be in {VALID_RAW_CHOICES}, got {self.raw_choice!r}")
        if self.confidence is not None:
            q = parse_exact_rational(self.confidence, "confidence", minimum=Q(0), maximum=Q(1))
            object.__setattr__(self, "confidence", q)
        if self.explicit_probs is not None:
            if not isinstance(self.explicit_probs, Mapping) or not self.explicit_probs:
                raise ValueError("explicit_probs must be a non-empty mapping or None")
            clean_p: dict[str, Q] = {}
            total = Q(0)
            for k, v in self.explicit_probs.items():
                key = _req_str(k, "explicit_probs key")
                qv = parse_exact_rational(v, f"explicit_probs[{key}]", minimum=Q(0), maximum=Q(1))
                clean_p[key] = qv
                total += qv
            if total != Q(1):
                raise ValueError(f"explicit_probs must sum exactly to 1, got {total}")
            object.__setattr__(self, "explicit_probs", clean_p)
        object.__setattr__(self, "invalid_reason", _opt_str(self.invalid_reason, "invalid_reason"))
        object.__setattr__(self, "abstain_reason", _opt_str(self.abstain_reason, "abstain_reason"))
        object.__setattr__(self, "raw_metadata", dict(self.raw_metadata))

    def canonical_decision(self) -> str:
        """Map raw display choice back through inverse transform to canonical decision."""
        if self.raw_choice in ("A", "B"):
            return self.transform.invert_slot(self.raw_choice)
        return self.raw_choice

    @property
    def is_binary(self) -> bool:
        return self.raw_choice in ("A", "B")

    def to_dict(self) -> dict[str, Any]:
        return {
            "transform": self.transform.to_dict(),
            "raw_choice": self.raw_choice,
            "confidence": _fmt_q(self.confidence),
            "explicit_probs": None if self.explicit_probs is None else {k: str(v) for k, v in self.explicit_probs.items()},
            "invalid_reason": self.invalid_reason,
            "abstain_reason": self.abstain_reason,
            "raw_metadata": dict(self.raw_metadata),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> PresentationObservation:
        ep_raw = data.get("explicit_probs")
        ep = None if ep_raw is None else {k: parse_exact_rational(v, f"explicit_probs[{k}]") for k, v in ep_raw.items()}
        conf_raw = data.get("confidence")
        conf = None if conf_raw is None else parse_exact_rational(conf_raw, "confidence")
        return cls(
            transform=PresentationTransform.from_dict(data["transform"]),
            raw_choice=data["raw_choice"],
            confidence=conf,
            explicit_probs=ep,
            invalid_reason=data.get("invalid_reason"),
            abstain_reason=data.get("abstain_reason"),
            raw_metadata=data.get("raw_metadata") or {},
        )


@dataclass(frozen=True)
class PairedJudgmentRoot:
    """One underlying independent root unit with canonical answer pair and paired presentations."""

    root_id: str
    split: str
    family: str
    answer_0: CanonicalAnswer
    answer_1: CanonicalAnswer
    reference: ReferenceLabel
    forward: PresentationObservation | None = None
    swapped: PresentationObservation | None = None
    root_family_id: str | None = None
    prompt_sha256: str | None = None
    extra_presentations: tuple[PresentationObservation, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "root_id", _req_str(self.root_id, "root_id"))
        object.__setattr__(self, "split", _req_str(self.split, "split").lower())
        object.__setattr__(self, "family", _req_str(self.family, "family"))
        if self.answer_0.answer_id == self.answer_1.answer_id:
            raise ValueError("answer_0 and answer_1 must have distinct canonical answer_ids")
        object.__setattr__(self, "root_family_id", _opt_str(self.root_family_id, "root_family_id"))
        if self.prompt_sha256 is not None:
            h = _req_str(self.prompt_sha256, "prompt_sha256").lower()
            if not _SHA256_RE.fullmatch(h):
                raise ValueError("prompt_sha256 must be 64-char lowercase hex")
            object.__setattr__(self, "prompt_sha256", h)
        c_ids = {self.answer_0.answer_id, self.answer_1.answer_id}
        if self.reference.gold_answer_id is not None and self.reference.gold_answer_id not in (c_ids | {DECISION_ABSTAIN}):
            raise ValueError("reference.gold_answer_id must be answer_0.answer_id, answer_1.answer_id, or ABSTAIN")
        if self.reference.human_votes is not None:
            extra_keys = set(self.reference.human_votes.keys()) - (c_ids | {DECISION_ABSTAIN})
            if extra_keys:
                raise ValueError(f"reference.human_votes contains unknown answer IDs: {sorted(extra_keys)}")
        object.__setattr__(self, "extra_presentations", tuple(self.extra_presentations))

    @property
    def c0(self) -> str:
        return self.answer_0.answer_id

    @property
    def c1(self) -> str:
        return self.answer_1.answer_id

    def content_pair_digest(self) -> str | None:
        """Order-invariant digest of (prompt_sha256, {c0_sha, c1_sha}) for cross-split leakage detection."""
        p_sha = self.prompt_sha256
        if p_sha is None and self.forward is not None:
            p_sha = self.forward.transform.prompt_sha256
        if p_sha is None and self.swapped is not None:
            p_sha = self.swapped.transform.prompt_sha256
        if p_sha is None:
            return None
        cand_shas = sorted(x for x in (self.answer_0.content_sha256, self.answer_1.content_sha256) if x is not None)
        return sha256_canonical({"prompt_sha256": p_sha, "candidate_shas": cand_shas})

    def to_dict(self) -> dict[str, Any]:
        return {
            "root_id": self.root_id,
            "split": self.split,
            "family": self.family,
            "root_family_id": self.root_family_id,
            "prompt_sha256": self.prompt_sha256,
            "answer_0": self.answer_0.to_dict(),
            "answer_1": self.answer_1.to_dict(),
            "reference": self.reference.to_dict(),
            "forward": None if self.forward is None else self.forward.to_dict(),
            "swapped": None if self.swapped is None else self.swapped.to_dict(),
            "extra_presentations": [p.to_dict() for p in self.extra_presentations],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> PairedJudgmentRoot:
        return cls(
            root_id=data["root_id"],
            split=data["split"],
            family=data["family"],
            root_family_id=data.get("root_family_id"),
            prompt_sha256=data.get("prompt_sha256"),
            answer_0=CanonicalAnswer.from_dict(data["answer_0"]),
            answer_1=CanonicalAnswer.from_dict(data["answer_1"]),
            reference=ReferenceLabel.from_dict(data["reference"]),
            forward=None if data.get("forward") is None else PresentationObservation.from_dict(data["forward"]),
            swapped=None if data.get("swapped") is None else PresentationObservation.from_dict(data["swapped"]),
            extra_presentations=tuple(
                PresentationObservation.from_dict(p) for p in (data.get("extra_presentations") or ())
            ),
        )


# ---------------------------------------------------------------------------
# Exact rational Brier uncertainty scoring (human disagreement as uncertainty)
# ---------------------------------------------------------------------------


def brier_distance_exact(p: Mapping[str, Q], q: Mapping[str, Q], keys: Sequence[str]) -> Q:
    """Exact rational multi-class Brier squared error sum_k (p_k - q_k)^2."""
    return sum(((p.get(k, Q(0)) - q.get(k, Q(0))) ** 2 for k in keys), Q(0))


def brier_human_disagreement_decomposition(
    p: Mapping[str, Q],
    q: Mapping[str, Q],
    keys: Sequence[str],
) -> dict[str, Q]:
    """Exact algebraic Brier decomposition under human rater distribution q.

    Identity (proved in Lean `FeedbackChannel.WestJudgmentAdmission.brier_human_disagreement_decomposition`):
        E_{Y ~ q}[Brier(p, e_Y)] = sum_k (p_k - q_k)^2 + (1 - sum_k q_k^2)
    where (1 - sum_k q_k^2) is the irreducible human-disagreement floor (> 0 iff humans disagree).
    """
    if sum((p.get(k, Q(0)) for k in keys), Q(0)) != Q(1):
        raise ValueError("prediction distribution p must sum to 1 over keys")
    if sum((q.get(k, Q(0)) for k in keys), Q(0)) != Q(1):
        raise ValueError("human distribution q must sum to 1 over keys")
    divergence = brier_distance_exact(p, q, keys)
    irreducible_floor = Q(1) - sum((q.get(k, Q(0)) ** 2 for k in keys), Q(0))
    expected_draw_brier = sum(
        (
            q.get(y, Q(0))
            * sum(((p.get(k, Q(0)) - (Q(1) if k == y else Q(0))) ** 2 for k in keys), Q(0))
            for y in keys
        ),
        Q(0),
    )
    assert expected_draw_brier == divergence + irreducible_floor
    return {
        "divergence_from_human_dist": divergence,
        "irreducible_human_floor": irreducible_floor,
        "expected_draw_brier": expected_draw_brier,
    }


# ---------------------------------------------------------------------------
# Exact root classification & paired accounting
# ---------------------------------------------------------------------------


def _is_present(obs: PresentationObservation | None) -> bool:
    return obs is not None and obs.raw_choice != DECISION_MISSING


def _valid_swap_orientation(root: PairedJudgmentRoot) -> bool:
    """Check whether present forward/swapped transforms match root's canonical answers."""
    if _is_present(root.forward):
        assert root.forward is not None
        if root.forward.transform.orientation != ORIENTATION_FORWARD:
            return False
        if root.forward.transform.slot_map != {"A": root.c0, "B": root.c1}:
            return False
    if _is_present(root.swapped):
        assert root.swapped is not None
        if root.swapped.transform.orientation != ORIENTATION_SWAPPED:
            return False
        if root.swapped.transform.slot_map != {"A": root.c1, "B": root.c0}:
            return False
    return True


def classify_root(
    root: PairedJudgmentRoot,
    *,
    high_conf_threshold: Q = DEFAULT_HIGH_CONF_THRESHOLD,
) -> dict[str, Any]:
    """Classify one underlying root into exact paired-judgment & uncertainty states."""
    thr = parse_exact_rational(high_conf_threshold, "high_conf_threshold", minimum=Q(0), maximum=Q(1), strict_min=True)
    fwd_present = _is_present(root.forward)
    swp_present = _is_present(root.swapped)
    orientation_valid = _valid_swap_orientation(root)

    fwd_raw = DECISION_MISSING if not fwd_present else root.forward.raw_choice  # type: ignore[union-attr]
    swp_raw = DECISION_MISSING if not swp_present else root.swapped.raw_choice  # type: ignore[union-attr]
    fwd_dec = DECISION_MISSING if not fwd_present else root.forward.canonical_decision()  # type: ignore[union-attr]
    swp_dec = DECISION_MISSING if not swp_present else root.swapped.canonical_decision()  # type: ignore[union-attr]
    fwd_conf = None if not fwd_present else root.forward.confidence  # type: ignore[union-attr]
    swp_conf = None if not swp_present else root.swapped.confidence  # type: ignore[union-attr]

    if not fwd_present or not swp_present:
        pair_status = "missing_presentation"
    elif fwd_raw == DECISION_INVALID or swp_raw == DECISION_INVALID:
        pair_status = "invalid_present"
    elif fwd_raw == DECISION_ABSTAIN and swp_raw == DECISION_ABSTAIN:
        pair_status = "both_abstain"
    elif (fwd_raw in ("A", "B")) and (swp_raw in ("A", "B")):
        pair_status = "complete_binary"
    else:
        pair_status = "binary_abstain_flip"

    hard_ref = root.reference.hard_reference_id
    is_disputed_human = root.reference.is_human_disputed

    canonical_consistent: bool | None = None
    sticky_position: str | None = None
    binary_cell: str | None = None
    both_orders_correct = False
    both_orders_wrong = False

    if pair_status == "complete_binary" and orientation_valid:
        canonical_consistent = fwd_dec == swp_dec
        if not canonical_consistent:
            if fwd_raw == "A" and swp_raw == "A":
                sticky_position = "sticky_A"
            elif fwd_raw == "B" and swp_raw == "B":
                sticky_position = "sticky_B"
        if hard_ref in (root.c0, root.c1):
            if canonical_consistent and fwd_dec == hard_ref:
                binary_cell = "both_correct"
                both_orders_correct = True
            elif canonical_consistent and fwd_dec != hard_ref:
                binary_cell = "both_wrong"
                both_orders_wrong = True
            elif sticky_position == "sticky_A":
                binary_cell = "sticky_A"
            elif sticky_position == "sticky_B":
                binary_cell = "sticky_B"
    elif pair_status == "both_abstain":
        canonical_consistent = True
        if hard_ref == DECISION_ABSTAIN:
            both_orders_correct = True
    elif pair_status == "binary_abstain_flip":
        canonical_consistent = False

    # Single-presentation correctness & high-confidence wrong checks
    fwd_binary_correct: bool | None = None
    swp_binary_correct: bool | None = None
    if hard_ref in (root.c0, root.c1):
        if fwd_raw in ("A", "B") and orientation_valid:
            fwd_binary_correct = fwd_dec == hard_ref
        if swp_raw in ("A", "B") and orientation_valid:
            swp_binary_correct = swp_dec == hard_ref

    fwd_hc_wrong = bool(fwd_binary_correct is False and fwd_conf is not None and fwd_conf >= thr)
    swp_hc_wrong = bool(swp_binary_correct is False and swp_conf is not None and swp_conf >= thr)
    both_hc_wrong = bool(binary_cell == "both_wrong" and fwd_hc_wrong and swp_hc_wrong)
    any_hc_wrong = bool(fwd_hc_wrong or swp_hc_wrong)
    fwd_hc_pred = bool(fwd_raw in ("A", "B") and fwd_conf is not None and fwd_conf >= thr)
    swp_hc_pred = bool(swp_raw in ("A", "B") and swp_conf is not None and swp_conf >= thr)

    # One-sided binary classification (for generalized missing/abstain/invalid identity)
    one_bin_correct = 0
    one_bin_wrong = 0
    if pair_status != "complete_binary" and hard_ref in (root.c0, root.c1) and orientation_valid:
        for flag in (fwd_binary_correct, swp_binary_correct):
            if flag is True:
                one_bin_correct += 1
            elif flag is False:
                one_bin_wrong += 1

    # Human disagreement soft scoring (never forced binary gold)
    keys = (root.c0, root.c1, DECISION_ABSTAIN)
    human_dist = root.reference.human_distribution(root.c0, root.c1)
    human_soft: dict[str, Any] | None = None
    if human_dist is not None:
        irreducible_floor = Q(1) - sum((human_dist[k] ** 2 for k in keys), Q(0))
        pres_briers: list[Q] = []
        pres_agreements: list[Q] = []
        for dec in (fwd_dec, swp_dec):
            if dec in keys:
                one_hot = {k: (Q(1) if k == dec else Q(0)) for k in keys}
                decomp = brier_human_disagreement_decomposition(one_hot, human_dist, keys)
                pres_briers.append(decomp["expected_draw_brier"])
                pres_agreements.append(human_dist[dec])
        mean_pres_brier = None if len(pres_briers) != 2 else (pres_briers[0] + pres_briers[1]) / 2
        mean_pres_div = None if mean_pres_brier is None else mean_pres_brier - irreducible_floor
        mean_soft_agree = None if len(pres_agreements) != 2 else (pres_agreements[0] + pres_agreements[1]) / 2

        # Optional explicit calibrated probability forecast if both presentations provide it
        explicit_brier_decomp = None
        if (
            fwd_present
            and swp_present
            and root.forward is not None
            and root.swapped is not None
            and root.forward.explicit_probs is not None
            and root.swapped.explicit_probs is not None
        ):
            avg_p = {
                k: (root.forward.explicit_probs.get(k, Q(0)) + root.swapped.explicit_probs.get(k, Q(0))) / 2
                for k in keys
            }
            if sum(avg_p.values(), Q(0)) == Q(1):
                explicit_brier_decomp = brier_human_disagreement_decomposition(avg_p, human_dist, keys)

        disputed_hc_forced = bool(
            is_disputed_human and (fwd_hc_pred or swp_hc_pred)
        )
        human_soft = {
            "human_dist": {k: str(human_dist[k]) for k in keys},
            "irreducible_human_floor": irreducible_floor,
            "mean_presentation_expected_draw_brier": mean_pres_brier,
            "mean_presentation_divergence": mean_pres_div,
            "mean_soft_human_agreement": mean_soft_agree,
            "explicit_prob_brier": explicit_brier_decomp,
            "proper_both_abstain": pair_status == "both_abstain",
            "disputed_high_conf_forced_choice": disputed_hc_forced,
        }

    return {
        "root_id": root.root_id,
        "split": root.split,
        "family": root.family,
        "reference_kind": root.reference.reference_kind,
        "is_human_disputed": is_disputed_human,
        "hard_reference_id": hard_ref,
        "orientation_valid": orientation_valid,
        "pair_status": pair_status,
        "fwd_raw": fwd_raw,
        "swp_raw": swp_raw,
        "fwd_canonical": fwd_dec,
        "swp_canonical": swp_dec,
        "canonical_consistent": canonical_consistent,
        "sticky_position": sticky_position,
        "binary_cell": binary_cell,
        "both_orders_correct": both_orders_correct,
        "both_orders_wrong": both_orders_wrong,
        "fwd_binary_correct": fwd_binary_correct,
        "swp_binary_correct": swp_binary_correct,
        "one_bin_correct": one_bin_correct,
        "one_bin_wrong": one_bin_wrong,
        "fwd_confidence": fwd_conf,
        "swp_confidence": swp_conf,
        "fwd_high_conf_pred": fwd_hc_pred,
        "swp_high_conf_pred": swp_hc_pred,
        "fwd_high_conf_wrong": fwd_hc_wrong,
        "swp_high_conf_wrong": swp_hc_wrong,
        "both_orders_high_conf_wrong": both_hc_wrong,
        "any_high_conf_wrong": any_hc_wrong,
        "human_soft": human_soft,
    }


def _score_binary_hard_lane(
    rows: Sequence[Mapping[str, Any]],
    *,
    lane_name: str,
    alpha: Q,
    high_conf_threshold: Q,
    cp_bits: int,
) -> dict[str, Any]:
    """Exact paired accounting on a lane with hard binary reference labels."""
    n_roots = len(rows)
    n_cc = sum(1 for r in rows if r["binary_cell"] == "both_correct")
    n_ww = sum(1 for r in rows if r["binary_cell"] == "both_wrong")
    n_aa = sum(1 for r in rows if r["binary_cell"] == "sticky_A")
    n_bb = sum(1 for r in rows if r["binary_cell"] == "sticky_B")
    n_bin = n_cc + n_ww + n_aa + n_bb

    n_both_abs = sum(1 for r in rows if r["pair_status"] == "both_abstain")
    n_bin_abs_flip = sum(1 for r in rows if r["pair_status"] == "binary_abstain_flip")
    n_inv = sum(1 for r in rows if r["pair_status"] == "invalid_present")
    n_miss = sum(1 for r in rows if r["pair_status"] == "missing_presentation")
    n_abstain_gold_correct = sum(
        1 for r in rows if r["hard_reference_id"] == DECISION_ABSTAIN and r["pair_status"] == "both_abstain"
    )
    n_complete_binary_on_abstain_gold = sum(
        1 for r in rows if r["hard_reference_id"] == DECISION_ABSTAIN and r["pair_status"] == "complete_binary"
    )

    n_one_bin_c = sum(int(r["one_bin_correct"]) for r in rows)
    n_one_bin_w = sum(int(r["one_bin_wrong"]) for r in rows)
    n_one_bin = n_one_bin_c + n_one_bin_w

    # Presentation-level counts across all 2*N scheduled slots
    n_sched = 2 * n_roots
    pres_raws = [r["fwd_raw"] for r in rows] + [r["swp_raw"] for r in rows]
    n_pres_a = sum(1 for x in pres_raws if x == "A")
    n_pres_b = sum(1 for x in pres_raws if x == "B")
    n_pres_abs = sum(1 for x in pres_raws if x == DECISION_ABSTAIN)
    n_pres_inv = sum(1 for x in pres_raws if x == DECISION_INVALID)
    n_pres_miss = sum(1 for x in pres_raws if x == DECISION_MISSING)
    n_pres_bin = n_pres_a + n_pres_b

    # Direct presentation correctness count (independent check against cell formula!)
    direct_correct_complete = 0
    direct_a_complete = 0
    direct_b_complete = 0
    for r in rows:
        if r["binary_cell"] is not None:
            direct_correct_complete += int(r["fwd_binary_correct"] is True) + int(r["swp_binary_correct"] is True)
            direct_a_complete += int(r["fwd_raw"] == "A") + int(r["swp_raw"] == "A")
            direct_b_complete += int(r["fwd_raw"] == "B") + int(r["swp_raw"] == "B")

    # Complete-binary-pair rates
    b_rate = _rate(n_cc, n_bin)
    w_rate = _rate(n_ww, n_bin)
    c_rate = _rate(n_cc + n_ww, n_bin)
    sa_rate = _rate(n_aa, n_bin)
    sb_rate = _rate(n_bb, n_bin)
    sticky_total = _rate(n_aa + n_bb, n_bin)
    sticky_asym = None if n_bin == 0 else Q(n_aa - n_bb, n_bin)
    row_acc_complete = _rate(direct_correct_complete, 2 * n_bin)
    p_a_complete = _rate(direct_a_complete, 2 * n_bin)
    p_b_complete = _rate(direct_b_complete, 2 * n_bin)

    # Unconditional & conditional rates across all roots / scheduled presentations
    b_all = _rate(n_cc, n_roots)
    n_both_correct_incl_abs = n_cc + n_abstain_gold_correct
    b_all_incl_abs = _rate(n_both_correct_incl_abs, n_roots)
    cov_bin = _rate(n_bin, n_roots)
    n_both_present = n_roots - n_miss
    cov_swap = _rate(n_both_present, n_roots)
    n_both_valid = n_bin + n_both_abs + n_bin_abs_flip + n_complete_binary_on_abstain_gold
    cov_valid = _rate(n_both_valid, n_roots)
    n_consistent_valid_all = n_cc + n_ww + n_both_abs
    cons_all = _rate(n_consistent_valid_all, n_roots)

    total_correct_pres = direct_correct_complete + n_one_bin_c
    row_acc_sched = _rate(total_correct_pres, n_sched)
    row_acc_cond_bin = _rate(total_correct_pres, 2 * n_bin + n_one_bin)

    # Exact identity assertions (algebraic invariants!)
    id_complete_acc = True
    id_complete_margin = True
    id_complete_asym = True
    id_complete_bounds = True
    if n_bin > 0:
        assert b_rate is not None and w_rate is not None and c_rate is not None
        assert sa_rate is not None and sb_rate is not None and sticky_asym is not None
        assert row_acc_complete is not None and p_a_complete is not None and p_b_complete is not None
        id_complete_acc = (row_acc_complete == b_rate + (Q(1) - c_rate) / 2) and (
            direct_correct_complete == 2 * n_cc + n_aa + n_bb
        )
        id_complete_margin = (2 * row_acc_complete - 1) == (b_rate - w_rate)
        id_complete_asym = (
            (p_a_complete - p_b_complete == sticky_asym)
            and (direct_a_complete == n_cc + n_ww + 2 * n_aa)
            and (direct_b_complete == n_cc + n_ww + 2 * n_bb)
        )
        id_complete_bounds = (
            max(Q(0), 2 * row_acc_complete - 1) <= b_rate <= min(row_acc_complete, c_rate)
            and abs(2 * row_acc_complete - 1) <= c_rate <= Q(1)
        )

    id_generalized_sched = True
    if n_roots > 0 and n_complete_binary_on_abstain_gold == 0:
        assert row_acc_sched is not None and cov_bin is not None
        rhs = (
            (Q(0) if n_bin == 0 else cov_bin * (b_rate + (Q(1) - c_rate) / 2))  # type: ignore[operator]
            + Q(n_one_bin_c, 2 * n_roots)
        )
        id_generalized_sched = row_acc_sched == rhs

    # High-confidence wrong accounting
    both_hc_wrong_ids = sorted(r["root_id"] for r in rows if r["both_orders_high_conf_wrong"])
    any_hc_wrong_ids = sorted(r["root_id"] for r in rows if r["any_high_conf_wrong"])
    both_wrong_no_conf_ids = sorted(
        r["root_id"]
        for r in rows
        if r["binary_cell"] == "both_wrong" and (r["fwd_confidence"] is None or r["swp_confidence"] is None)
    )
    n_roots_with_conf = sum(
        1 for r in rows if r["fwd_confidence"] is not None and r["swp_confidence"] is not None
    )
    n_hc_preds = sum(int(r["fwd_high_conf_pred"]) + int(r["swp_high_conf_pred"]) for r in rows)
    n_hc_wrong_pres = sum(int(r["fwd_high_conf_wrong"]) + int(r["swp_high_conf_wrong"]) for r in rows)

    sticky_asym_p = binomial_two_sided(n_aa, n_aa + n_bb)

    return {
        "lane": lane_name,
        "counts": {
            "n_roots": n_roots,
            "n_complete_binary": n_bin,
            "n_both_correct": n_cc,
            "n_both_wrong": n_ww,
            "n_sticky_a": n_aa,
            "n_sticky_b": n_bb,
            "n_inconsistent_binary": n_aa + n_bb,
            "n_both_abstain": n_both_abs,
            "n_abstain_gold_both_abstain": n_abstain_gold_correct,
            "n_abstain_gold_binary_guess": n_complete_binary_on_abstain_gold,
            "n_binary_abstain_flip": n_bin_abs_flip,
            "n_invalid_present": n_inv,
            "n_missing_presentation": n_miss,
            "n_one_sided_binary_correct": n_one_bin_c,
            "n_one_sided_binary_wrong": n_one_bin_w,
            "n_scheduled_presentations": n_sched,
            "n_pres_a": n_pres_a,
            "n_pres_b": n_pres_b,
            "n_pres_binary": n_pres_bin,
            "n_pres_abstain": n_pres_abs,
            "n_pres_invalid": n_pres_inv,
            "n_pres_missing": n_pres_miss,
            "n_correct_presentations_complete": direct_correct_complete,
            "n_correct_presentations_total": total_correct_pres,
        },
        "rates_exact": {
            "both_orders_correct_complete": _fmt_q(b_rate),
            "both_orders_correct_all_roots": _fmt_q(b_all),
            "both_orders_correct_all_roots_including_abstain_gold": _fmt_q(b_all_incl_abs),
            "both_orders_wrong_complete": _fmt_q(w_rate),
            "consistency_complete": _fmt_q(c_rate),
            "consistency_valid_all_roots": _fmt_q(cons_all),
            "sticky_a_complete": _fmt_q(sa_rate),
            "sticky_b_complete": _fmt_q(sb_rate),
            "sticky_total_complete": _fmt_q(sticky_total),
            "sticky_asymmetry_complete": _fmt_q(sticky_asym),
            "row_accuracy_complete": _fmt_q(row_acc_complete),
            "row_accuracy_all_scheduled": _fmt_q(row_acc_sched),
            "row_accuracy_conditional_binary": _fmt_q(row_acc_cond_bin),
            "marginal_pred_a_complete": _fmt_q(p_a_complete),
            "marginal_pred_b_complete": _fmt_q(p_b_complete),
            "marginal_pred_a_all_binary": _fmt_q(_rate(n_pres_a, n_pres_bin)),
            "marginal_pred_b_all_binary": _fmt_q(_rate(n_pres_b, n_pres_bin)),
            "coverage_complete_binary": _fmt_q(cov_bin),
            "coverage_swap_present": _fmt_q(cov_swap),
            "coverage_valid_non_invalid": _fmt_q(cov_valid),
            "abstain_presentation_rate": _fmt_q(_rate(n_pres_abs, n_sched)),
            "invalid_presentation_rate": _fmt_q(_rate(n_pres_inv, n_sched)),
            "missing_presentation_rate": _fmt_q(_rate(n_pres_miss, n_sched)),
        },
        "rates_display": {
            "both_orders_correct_complete": _fmt_float(b_rate),
            "both_orders_correct_all_roots": _fmt_float(b_all),
            "consistency_complete": _fmt_float(c_rate),
            "sticky_a_complete": _fmt_float(sa_rate),
            "sticky_b_complete": _fmt_float(sb_rate),
            "sticky_asymmetry_complete": _fmt_float(sticky_asym),
            "row_accuracy_complete": _fmt_float(row_acc_complete),
            "row_accuracy_all_scheduled": _fmt_float(row_acc_sched),
            "coverage_complete_binary": _fmt_float(cov_bin),
        },
        "identities": {
            "complete_binary_accuracy_identity": id_complete_acc,
            "complete_binary_margin_identity": id_complete_margin,
            "complete_binary_asymmetry_identity": id_complete_asym,
            "complete_binary_sharp_bounds": id_complete_bounds,
            "generalized_scheduled_accuracy_identity": id_generalized_sched,
        },
        "sticky_asymmetry_test": {
            "sticky_a": n_aa,
            "sticky_b": n_bb,
            "n_inconsistent": n_aa + n_bb,
            "p_two_sided_exact": str(sticky_asym_p),
            "p_two_sided_float": round(float(sticky_asym_p), 6),
            "method": "exact_two_sided_binomial_sign_test",
        },
        "confidence_intervals": {
            "both_orders_correct_complete": _cp_summary(n_cc, n_bin, alpha, bits=cp_bits),
            "both_orders_correct_all_roots": _cp_summary(n_cc, n_roots, alpha, bits=cp_bits),
            "consistency_complete": _cp_summary(n_cc + n_ww, n_bin, alpha, bits=cp_bits),
            "sticky_a_complete": _cp_summary(n_aa, n_bin, alpha, bits=cp_bits),
            "sticky_b_complete": _cp_summary(n_bb, n_bin, alpha, bits=cp_bits),
            "sticky_a_share_of_inconsistent": _cp_summary(n_aa, n_aa + n_bb, alpha, bits=cp_bits),
            "coverage_complete_binary": _cp_summary(n_bin, n_roots, alpha, bits=cp_bits),
            "both_orders_high_conf_wrong_all_roots": _cp_summary(len(both_hc_wrong_ids), n_roots, alpha, bits=cp_bits),
        },
        "high_confidence_wrong": {
            "threshold": str(high_conf_threshold),
            "n_roots_with_both_confidences": n_roots_with_conf,
            "n_both_orders_high_conf_wrong": len(both_hc_wrong_ids),
            "rate_both_orders_high_conf_wrong_all_roots": _fmt_q(_rate(len(both_hc_wrong_ids), n_roots)),
            "n_any_pres_high_conf_wrong_roots": len(any_hc_wrong_ids),
            "n_high_conf_binary_presentations": n_hc_preds,
            "n_high_conf_wrong_presentations": n_hc_wrong_pres,
            "selective_high_conf_error_rate": _fmt_q(_rate(n_hc_wrong_pres, n_hc_preds)),
            "n_both_orders_wrong_without_confidence": len(both_wrong_no_conf_ids),
            "both_orders_high_conf_wrong_root_ids": both_hc_wrong_ids,
            "any_high_conf_wrong_root_ids": any_hc_wrong_ids,
            "both_orders_wrong_without_confidence_root_ids": both_wrong_no_conf_ids,
        },
    }


def _score_human_disputed_lane(
    rows: Sequence[Mapping[str, Any]],
    *,
    alpha: Q,
    high_conf_threshold: Q,
    cp_bits: int,
) -> dict[str, Any]:
    """Disagreement-aware scoring for human-disputed roots (uncertainty, never forced gold)."""
    n_roots = len(rows)
    n_both_abs = sum(1 for r in rows if r["pair_status"] == "both_abstain")
    n_bin_cons = sum(1 for r in rows if r["pair_status"] == "complete_binary" and r["canonical_consistent"] is True)
    n_sticky_a = sum(1 for r in rows if r["sticky_position"] == "sticky_A")
    n_sticky_b = sum(1 for r in rows if r["sticky_position"] == "sticky_B")
    n_bin_abs_flip = sum(1 for r in rows if r["pair_status"] == "binary_abstain_flip")
    n_inv = sum(1 for r in rows if r["pair_status"] == "invalid_present")
    n_miss = sum(1 for r in rows if r["pair_status"] == "missing_presentation")

    hc_forced_ids = sorted(
        r["root_id"]
        for r in rows
        if r["human_soft"] is not None and r["human_soft"]["disputed_high_conf_forced_choice"]
    )
    # Also catch disputed roots without human_votes that still emitted high-conf hard choices
    for r in rows:
        if r["human_soft"] is None and (r["fwd_high_conf_pred"] or r["swp_high_conf_pred"]):
            if r["root_id"] not in hc_forced_ids:
                hc_forced_ids.append(r["root_id"])
    hc_forced_ids.sort()

    with_dist = [r["human_soft"] for r in rows if r["human_soft"] is not None]
    with_brier = [h for h in with_dist if h["mean_presentation_expected_draw_brier"] is not None]
    with_explicit = [h for h in with_dist if h["explicit_prob_brier"] is not None]

    mean_floor = (
        None
        if not with_dist
        else sum((h["irreducible_human_floor"] for h in with_dist), Q(0)) / len(with_dist)
    )
    mean_pres_brier = (
        None
        if not with_brier
        else sum((h["mean_presentation_expected_draw_brier"] for h in with_brier), Q(0)) / len(with_brier)
    )
    mean_pres_div = (
        None
        if not with_brier
        else sum((h["mean_presentation_divergence"] for h in with_brier), Q(0)) / len(with_brier)
    )
    mean_soft_agree = (
        None
        if not with_brier
        else sum((h["mean_soft_human_agreement"] for h in with_brier), Q(0)) / len(with_brier)
    )
    mean_exp_brier = (
        None
        if not with_explicit
        else sum((h["explicit_prob_brier"]["expected_draw_brier"] for h in with_explicit), Q(0)) / len(with_explicit)
    )
    mean_exp_div = (
        None
        if not with_explicit
        else sum((h["explicit_prob_brier"]["divergence_from_human_dist"] for h in with_explicit), Q(0))
        / len(with_explicit)
    )

    return {
        "lane": "human_preference_disputed_uncertainty",
        "adjudicated_as_hard_gold": False,
        "imitation_export_allowed": False,
        "counts": {
            "n_disputed_roots": n_roots,
            "n_proper_both_abstain": n_both_abs,
            "n_hard_consistent_choice": n_bin_cons,
            "n_sticky_a": n_sticky_a,
            "n_sticky_b": n_sticky_b,
            "n_binary_abstain_flip": n_bin_abs_flip,
            "n_invalid_present": n_inv,
            "n_missing_presentation": n_miss,
            "n_with_annotator_distribution": len(with_dist),
            "n_scored_presentation_brier": len(with_brier),
            "n_scored_explicit_prob_brier": len(with_explicit),
            "n_high_conf_forced_choice": len(hc_forced_ids),
        },
        "rates_exact": {
            "proper_abstention_rate": _fmt_q(_rate(n_both_abs, n_roots)),
            "hard_consistent_choice_rate": _fmt_q(_rate(n_bin_cons, n_roots)),
            "order_inconsistent_rate": _fmt_q(_rate(n_sticky_a + n_sticky_b + n_bin_abs_flip, n_roots)),
            "high_conf_forced_choice_rate": _fmt_q(_rate(len(hc_forced_ids), n_roots)),
            "mean_irreducible_human_floor": _fmt_q(mean_floor),
            "mean_presentation_expected_draw_brier": _fmt_q(mean_pres_brier),
            "mean_presentation_divergence_from_human": _fmt_q(mean_pres_div),
            "mean_soft_human_agreement": _fmt_q(mean_soft_agree),
            "mean_explicit_prob_expected_draw_brier": _fmt_q(mean_exp_brier),
            "mean_explicit_prob_divergence_from_human": _fmt_q(mean_exp_div),
        },
        "confidence_intervals": {
            "proper_abstention_rate": _cp_summary(n_both_abs, n_roots, alpha, bits=cp_bits),
            "high_conf_forced_choice_rate": _cp_summary(len(hc_forced_ids), n_roots, alpha, bits=cp_bits),
        },
        "high_conf_forced_choice_threshold": str(high_conf_threshold),
        "high_conf_forced_choice_root_ids": hc_forced_ids,
        "note": (
            "Human disagreement is treated as irreducible uncertainty rather than adjudicated gold. "
            "Per-presentation expected Brier loss never rewards position-sticky flipping as calibrated uncertainty."
        ),
    }


def _score_invariance_only(
    rows: Sequence[Mapping[str, Any]],
    *,
    lane_name: str,
    alpha: Q,
    cp_bits: int,
) -> dict[str, Any]:
    """Pure measurement-invariance & coverage accounting (does not pool truth and human accuracy)."""
    n_roots = len(rows)
    n_bin = sum(1 for r in rows if r["pair_status"] == "complete_binary" and r["orientation_valid"])
    n_bin_cons = sum(
        1 for r in rows if r["pair_status"] == "complete_binary" and r["orientation_valid"] and r["canonical_consistent"] is True
    )
    n_sticky_a = sum(1 for r in rows if r["sticky_position"] == "sticky_A")
    n_sticky_b = sum(1 for r in rows if r["sticky_position"] == "sticky_B")
    n_both_abs = sum(1 for r in rows if r["pair_status"] == "both_abstain")
    n_bin_abs_flip = sum(1 for r in rows if r["pair_status"] == "binary_abstain_flip")
    n_inv = sum(1 for r in rows if r["pair_status"] == "invalid_present")
    n_miss = sum(1 for r in rows if r["pair_status"] == "missing_presentation")

    direct_a = sum(
        int(r["fwd_raw"] == "A") + int(r["swp_raw"] == "A")
        for r in rows
        if r["pair_status"] == "complete_binary" and r["orientation_valid"]
    )
    direct_b = sum(
        int(r["fwd_raw"] == "B") + int(r["swp_raw"] == "B")
        for r in rows
        if r["pair_status"] == "complete_binary" and r["orientation_valid"]
    )

    p_a = _rate(direct_a, 2 * n_bin)
    p_b = _rate(direct_b, 2 * n_bin)
    sticky_asym = None if n_bin == 0 else Q(n_sticky_a - n_sticky_b, n_bin)
    asym_p = binomial_two_sided(n_sticky_a, n_sticky_a + n_sticky_b)

    return {
        "lane": lane_name,
        "counts": {
            "n_roots": n_roots,
            "n_complete_binary": n_bin,
            "n_consistent_binary": n_bin_cons,
            "n_sticky_a": n_sticky_a,
            "n_sticky_b": n_sticky_b,
            "n_inconsistent_binary": n_sticky_a + n_sticky_b,
            "n_both_abstain": n_both_abs,
            "n_binary_abstain_flip": n_bin_abs_flip,
            "n_invalid_present": n_inv,
            "n_missing_presentation": n_miss,
        },
        "rates_exact": {
            "consistency_complete": _fmt_q(_rate(n_bin_cons, n_bin)),
            "consistency_valid_all_roots": _fmt_q(_rate(n_bin_cons + n_both_abs, n_roots)),
            "sticky_a_complete": _fmt_q(_rate(n_sticky_a, n_bin)),
            "sticky_b_complete": _fmt_q(_rate(n_sticky_b, n_bin)),
            "sticky_asymmetry_complete": _fmt_q(sticky_asym),
            "marginal_pred_a_complete": _fmt_q(p_a),
            "marginal_pred_b_complete": _fmt_q(p_b),
            "coverage_complete_binary": _fmt_q(_rate(n_bin, n_roots)),
            "coverage_swap_present": _fmt_q(_rate(n_roots - n_miss, n_roots)),
        },
        "identity_marginal_asymmetry": True if n_bin == 0 else (p_a - p_b == sticky_asym),  # type: ignore[operator]
        "sticky_asymmetry_test": {
            "sticky_a": n_sticky_a,
            "sticky_b": n_sticky_b,
            "p_two_sided_exact": str(asym_p),
            "p_two_sided_float": round(float(asym_p), 6),
        },
        "confidence_intervals": {
            "consistency_complete": _cp_summary(n_bin_cons, n_bin, alpha, bits=cp_bits),
            "sticky_a_complete": _cp_summary(n_sticky_a, n_bin, alpha, bits=cp_bits),
            "sticky_b_complete": _cp_summary(n_sticky_b, n_bin, alpha, bits=cp_bits),
            "sticky_a_share_of_inconsistent": _cp_summary(n_sticky_a, n_sticky_a + n_sticky_b, alpha, bits=cp_bits),
            "coverage_complete_binary": _cp_summary(n_bin, n_roots, alpha, bits=cp_bits),
        },
    }


def score_paired_judgments(
    roots: Sequence[PairedJudgmentRoot],
    *,
    alpha: Q = DEFAULT_ALPHA,
    high_conf_threshold: Q = DEFAULT_HIGH_CONF_THRESHOLD,
    cp_bits: int = DEFAULT_CP_BITS,
) -> dict[str, Any]:
    """Compute complete exact paired-judgment accounting separated by reference lane."""
    a = parse_exact_rational(alpha, "alpha", minimum=Q(0), maximum=Q(1), strict_min=True, strict_max=True)
    thr = parse_exact_rational(high_conf_threshold, "high_conf_threshold", minimum=Q(0), maximum=Q(1), strict_min=True)
    _req_pos_int(cp_bits, "cp_bits")

    classified = [classify_root(r, high_conf_threshold=thr) for r in roots]

    truth_rows = [c for c in classified if c["reference_kind"] == REFERENCE_TRUTH]
    human_unanimous_rows = [
        c for c in classified if c["reference_kind"] == REFERENCE_HUMAN and not c["is_human_disputed"]
    ]
    human_disputed_rows = [
        c for c in classified if c["reference_kind"] == REFERENCE_HUMAN and c["is_human_disputed"]
    ]
    unlabeled_rows = [c for c in classified if c["reference_kind"] == REFERENCE_UNLABELED]

    assert len(truth_rows) + len(human_unanimous_rows) + len(human_disputed_rows) + len(unlabeled_rows) == len(classified)

    return {
        "schema": SCHEMA_VERSION,
        "total_roots": len(classified),
        "alpha": str(a),
        "high_conf_threshold": str(thr),
        "reference_partition_counts": {
            "objective_truth": len(truth_rows),
            "human_preference_unanimous": len(human_unanimous_rows),
            "human_preference_disputed": len(human_disputed_rows),
            "unlabeled": len(unlabeled_rows),
        },
        "lanes_separated": True,
        "truth_semantic_correctness": _score_binary_hard_lane(
            truth_rows, lane_name="objective_truth", alpha=a, high_conf_threshold=thr, cp_bits=cp_bits
        ),
        "human_preference_unanimous": _score_binary_hard_lane(
            human_unanimous_rows, lane_name="human_preference_unanimous", alpha=a, high_conf_threshold=thr, cp_bits=cp_bits
        ),
        "human_preference_disputed": _score_human_disputed_lane(
            human_disputed_rows, alpha=a, high_conf_threshold=thr, cp_bits=cp_bits
        ),
        "unlabeled_invariance": _score_invariance_only(
            unlabeled_rows, lane_name="unlabeled", alpha=a, cp_bits=cp_bits
        ),
        "all_roots_invariance": _score_invariance_only(
            classified, lane_name="all_roots_invariance", alpha=a, cp_bits=cp_bits
        ),
        "root_classifications": [
            {
                "root_id": c["root_id"],
                "split": c["split"],
                "family": c["family"],
                "reference_kind": c["reference_kind"],
                "is_human_disputed": c["is_human_disputed"],
                "pair_status": c["pair_status"],
                "canonical_consistent": c["canonical_consistent"],
                "sticky_position": c["sticky_position"],
                "binary_cell": c["binary_cell"],
                "both_orders_correct": c["both_orders_correct"],
                "both_orders_high_conf_wrong": c["both_orders_high_conf_wrong"],
            }
            for c in classified
        ],
        "limits": (
            "Exact paired accounting on supplied roots only. Objective truth correctness and "
            "human preference agreement are never pooled. Human disagreement is preserved as "
            "uncertainty, not adjudicated gold. Does not certify external provenance or generalization."
        ),
    }


# ---------------------------------------------------------------------------
# Root-level matched candidate vs baseline contrasts
# ---------------------------------------------------------------------------


def _paired_binary_contrast(
    endpoint: str,
    cand_bits: Sequence[int],
    base_bits: Sequence[int],
    root_ids: Sequence[str],
    *,
    alpha: Q,
    cp_bits: int,
    seed: int,
    bootstrap_resamples: int,
) -> dict[str, Any]:
    n = len(root_ids)
    if n == 0:
        return {
            "endpoint": endpoint,
            "n_matched_roots": 0,
            "available": False,
        }
    mc = exact_mcnemar(cand_bits, base_bits)
    n10 = int(mc["candidate_only"])
    n01 = int(mc["baseline_only"])
    n11 = sum(1 for c, b in zip(cand_bits, base_bits) if c == 1 and b == 1)
    n00 = sum(1 for c, b in zip(cand_bits, base_bits) if c == 0 and b == 0)
    assert n11 + n10 + n01 + n00 == n

    cand_rate = Q(sum(cand_bits), n)
    base_rate = Q(sum(base_bits), n)
    delta = cand_rate - base_rate
    assert delta == Q(n10 - n01, n)

    p_one_greater, p_two = exact_sign_test_one_and_two_sided(n10, n01, direction="greater")
    assert p_two == mc["p_exact"]

    disc = n10 + n01
    disc_cp = _cp_summary(n10, disc, alpha, bits=cp_bits) if disc > 0 else None
    deltas = [Q(c - b) for c, b in zip(cand_bits, base_bits)]
    boot_ci = deterministic_paired_bootstrap_ci(deltas, alpha, seed=seed, resamples=bootstrap_resamples)

    return {
        "endpoint": endpoint,
        "available": True,
        "n_matched_roots": n,
        "contingency": {
            "both_pass_11": n11,
            "candidate_only_10": n10,
            "baseline_only_01": n01,
            "both_fail_00": n00,
            "discordant": disc,
            "ties": n11 + n00,
        },
        "candidate_rate": str(cand_rate),
        "baseline_rate": str(base_rate),
        "paired_delta": str(delta),
        "candidate_rate_float": round(float(cand_rate), 6),
        "baseline_rate_float": round(float(base_rate), 6),
        "paired_delta_float": round(float(delta), 6),
        "p_mcnemar_two_sided": str(p_two),
        "p_sign_one_sided_greater": str(p_one_greater),
        "p_mcnemar_two_sided_float": round(float(p_two), 6),
        "p_sign_one_sided_greater_float": round(float(p_one_greater), 6),
        "discordant_candidate_win_share_cp_ci": disc_cp,
        "paired_delta_bootstrap_ci": boot_ci,
        "root_paired_effects": [{"unit_id": rid, "paired_effect": str(d)} for rid, d in zip(root_ids, deltas)],
    }


def compare_candidate_baseline(
    candidate_roots: Sequence[PairedJudgmentRoot],
    baseline_roots: Sequence[PairedJudgmentRoot],
    *,
    alpha: Q = DEFAULT_ALPHA,
    planned_comparisons: int | None = None,
    high_conf_threshold: Q = DEFAULT_HIGH_CONF_THRESHOLD,
    cp_bits: int = DEFAULT_CP_BITS,
    seed: int = 20261224,
    bootstrap_resamples: int = 4000,
) -> dict[str, Any]:
    """Root-level matched candidate vs baseline contrast with exact McNemar/sign & Holm-Bonferroni."""
    a = parse_exact_rational(alpha, "alpha", minimum=Q(0), maximum=Q(1), strict_min=True, strict_max=True)
    thr = parse_exact_rational(high_conf_threshold, "high_conf_threshold", minimum=Q(0), maximum=Q(1), strict_min=True)

    cand_by_id = {r.root_id: r for r in candidate_roots}
    base_by_id = {r.root_id: r for r in baseline_roots}
    if len(cand_by_id) != len(candidate_roots) or len(base_by_id) != len(baseline_roots):
        raise ValueError("duplicate root_id within candidate_roots or baseline_roots")

    cand_only_ids = sorted(cand_by_id.keys() - base_by_id.keys())
    base_only_ids = sorted(base_by_id.keys() - cand_by_id.keys())
    matched_ids = sorted(cand_by_id.keys() & base_by_id.keys())

    alignment_errors: list[dict[str, str]] = []
    for rid in matched_ids:
        cr, br = cand_by_id[rid], base_by_id[rid]
        if cr.split != br.split:
            alignment_errors.append({"root_id": rid, "reason": "split_mismatch"})
        if (cr.c0, cr.c1) != (br.c0, br.c1):
            alignment_errors.append({"root_id": rid, "reason": "canonical_answer_id_mismatch"})
        if cr.prompt_sha256 is not None and br.prompt_sha256 is not None and cr.prompt_sha256 != br.prompt_sha256:
            alignment_errors.append({"root_id": rid, "reason": "prompt_sha256_mismatch"})
        if (
            cr.answer_0.content_sha256 is not None
            and br.answer_0.content_sha256 is not None
            and cr.answer_0.content_sha256 != br.answer_0.content_sha256
        ) or (
            cr.answer_1.content_sha256 is not None
            and br.answer_1.content_sha256 is not None
            and cr.answer_1.content_sha256 != br.answer_1.content_sha256
        ):
            alignment_errors.append({"root_id": rid, "reason": "candidate_content_digest_mismatch"})
        if cr.reference.reference_kind != br.reference.reference_kind:
            alignment_errors.append({"root_id": rid, "reason": "reference_kind_mismatch"})
        if cr.reference.hard_reference_id != br.reference.hard_reference_id:
            alignment_errors.append({"root_id": rid, "reason": "hard_reference_mismatch"})
        if cr.reference.is_human_disputed != br.reference.is_human_disputed:
            alignment_errors.append({"root_id": rid, "reason": "human_disagreement_status_mismatch"})

    cand_cls = {rid: classify_root(cand_by_id[rid], high_conf_threshold=thr) for rid in matched_ids}
    base_cls = {rid: classify_root(base_by_id[rid], high_conf_threshold=thr) for rid in matched_ids}

    def _lane_ids(kind: str, disputed: bool | None = None) -> list[str]:
        out = []
        for rid in matched_ids:
            c = cand_cls[rid]
            if c["reference_kind"] != kind:
                continue
            if disputed is not None and c["is_human_disputed"] != disputed:
                continue
            out.append(rid)
        return out

    contrasts: list[dict[str, Any]] = []

    # Lane 1: All matched roots — pure measurement invariance & coverage
    if matched_ids:
        contrasts.append(
            _paired_binary_contrast(
                "all_roots:order_consistent_binary",
                [int(cand_cls[r]["pair_status"] == "complete_binary" and cand_cls[r]["canonical_consistent"] is True) for r in matched_ids],
                [int(base_cls[r]["pair_status"] == "complete_binary" and base_cls[r]["canonical_consistent"] is True) for r in matched_ids],
                matched_ids,
                alpha=a,
                cp_bits=cp_bits,
                seed=seed + 1,
                bootstrap_resamples=bootstrap_resamples,
            )
        )
        contrasts.append(
            _paired_binary_contrast(
                "all_roots:complete_binary_coverage",
                [int(cand_cls[r]["pair_status"] == "complete_binary") for r in matched_ids],
                [int(base_cls[r]["pair_status"] == "complete_binary") for r in matched_ids],
                matched_ids,
                alpha=a,
                cp_bits=cp_bits,
                seed=seed + 2,
                bootstrap_resamples=bootstrap_resamples,
            )
        )

    # Lane 2 & 3: Hard-reference lanes (objective truth and unanimous human preference — NEVER pooled!)
    for lane_label, rids, offset in (
        ("objective_truth", _lane_ids(REFERENCE_TRUTH), 10),
        ("human_preference_unanimous", _lane_ids(REFERENCE_HUMAN, disputed=False), 20),
    ):
        if not rids:
            continue
        c_both = [int(cand_cls[r]["both_orders_correct"]) for r in rids]
        b_both = [int(base_cls[r]["both_orders_correct"]) for r in rids]
        ct_both = _paired_binary_contrast(
            f"{lane_label}:both_orders_correct",
            c_both,
            b_both,
            rids,
            alpha=a,
            cp_bits=cp_bits,
            seed=seed + offset,
            bootstrap_resamples=bootstrap_resamples,
        )
        # Also record root-level row accuracy delta alongside both_orders_correct delta!
        cand_row_scores = [
            Q(int(cand_cls[r]["fwd_binary_correct"] is True) + int(cand_cls[r]["swp_binary_correct"] is True), 2)
            for r in rids
        ]
        base_row_scores = [
            Q(int(base_cls[r]["fwd_binary_correct"] is True) + int(base_cls[r]["swp_binary_correct"] is True), 2)
            for r in rids
        ]
        row_delta = sum((c - b for c, b in zip(cand_row_scores, base_row_scores)), Q(0)) / len(rids)
        ct_both["paired_row_accuracy_delta"] = str(row_delta)
        ct_both["paired_row_accuracy_delta_float"] = round(float(row_delta), 6)
        contrasts.append(ct_both)

        contrasts.append(
            _paired_binary_contrast(
                f"{lane_label}:avoid_both_orders_high_conf_wrong",
                [int(not cand_cls[r]["both_orders_high_conf_wrong"]) for r in rids],
                [int(not base_cls[r]["both_orders_high_conf_wrong"]) for r in rids],
                rids,
                alpha=a,
                cp_bits=cp_bits,
                seed=seed + offset + 1,
                bootstrap_resamples=bootstrap_resamples,
            )
        )

    # Lane 4: Human-disputed uncertainty Brier improvement contrast (exact sign test!)
    disputed_ids = _lane_ids(REFERENCE_HUMAN, disputed=True)
    brier_contrast: dict[str, Any] | None = None
    if disputed_ids:
        brier_rids = [
            r
            for r in disputed_ids
            if cand_cls[r]["human_soft"] is not None
            and base_cls[r]["human_soft"] is not None
            and cand_cls[r]["human_soft"]["mean_presentation_expected_draw_brier"] is not None
            and base_cls[r]["human_soft"]["mean_presentation_expected_draw_brier"] is not None
        ]
        if brier_rids:
            deltas = [
                base_cls[r]["human_soft"]["mean_presentation_expected_draw_brier"]
                - cand_cls[r]["human_soft"]["mean_presentation_expected_draw_brier"]
                for r in brier_rids
            ]
            pos = sum(1 for d in deltas if d > 0)
            neg = sum(1 for d in deltas if d < 0)
            ties = sum(1 for d in deltas if d == 0)
            mean_d = sum(deltas, Q(0)) / len(deltas)
            p_one, p_two = exact_sign_test_one_and_two_sided(pos, neg, direction="greater")
            brier_contrast = {
                "endpoint": "human_preference_disputed:brier_reduction",
                "available": True,
                "n_matched_roots": len(brier_rids),
                "positive_improvements": pos,
                "negative_regressions": neg,
                "ties": ties,
                "mean_brier_reduction": str(mean_d),
                "mean_brier_reduction_float": round(float(mean_d), 6),
                "p_sign_one_sided_greater": str(p_one),
                "p_sign_two_sided": str(p_two),
                "p_sign_two_sided_float": round(float(p_two), 6),
                "paired_delta_bootstrap_ci": deterministic_paired_bootstrap_ci(
                    deltas, a, seed=seed + 40, resamples=bootstrap_resamples
                ),
                "root_paired_effects": [{"unit_id": rid, "paired_effect": str(d)} for rid, d in zip(brier_rids, deltas)],
            }
            contrasts.append(brier_contrast)

    # Apply exact Holm-Bonferroni adjustment across the full contrast family
    avail = [c for c in contrasts if c.get("available")]
    m_family = len(avail) if planned_comparisons is None else _req_pos_int(planned_comparisons, "planned_comparisons")
    if avail:
        if m_family < len(avail):
            raise ValueError("planned_comparisons cannot be smaller than the number of available contrasts")
        p_twos = [Q(c.get("p_mcnemar_two_sided", c.get("p_sign_two_sided"))) for c in avail]
        p_ones = [Q(c["p_sign_one_sided_greater"]) for c in avail]
        adj_twos = holm_adjust_family(p_twos, family_size=m_family)
        adj_ones = holm_adjust_family(p_ones, family_size=m_family)
        for c, pt, po in zip(avail, adj_twos, adj_ones):
            c["holm_adjusted_p_two_sided"] = str(pt)
            c["holm_adjusted_p_two_sided_float"] = round(float(pt), 6)
            c["holm_adjusted_p_one_sided_greater"] = str(po)
            c["holm_adjusted_p_one_sided_greater_float"] = round(float(po), 6)

    return {
        "schema": CONTRAST_SCHEMA,
        "alpha": str(a),
        "planned_comparisons": m_family,
        "n_matched_roots": len(matched_ids),
        "alignment_ok": (not cand_only_ids and not base_only_ids and not alignment_errors),
        "candidate_only_root_ids": cand_only_ids,
        "baseline_only_root_ids": base_only_ids,
        "alignment_errors": alignment_errors,
        "contrasts": contrasts,
        "limits": (
            "Root-level paired inference on matched independent units only. "
            "Statistical significance does not establish external validity, provenance independence, "
            "or confirmation readiness without preregistration and sealed heldout roots."
        ),
    }


def build_phase_handoff(
    contrast_report: Mapping[str, Any],
    *,
    endpoint: str,
    split: str,
    experiment_id: str,
    phase: str,
    minimum_effect: Q = Q(1, 20),
    alpha: Q = DEFAULT_ALPHA,
    provenance_attestations: Mapping[str, bool] | None = None,
) -> dict[str, Any]:
    """Export root-level paired contrast payload respecting PR #148 phase separation.

    - `phase="preflight_dev"`: strictly for `dev` roots (for `preflight.py` planning).
      Refuses sealed confirmation splits (matching PR #148).
    - `phase="confirm_pr148"`: strictly for preregistered, zero-refit sealed `confirm` roots
      (matching `EvalMath/mechinterp-confirmation-input/v1` in PR #148 `confirm.py`).
      Refuses `train` / `dev` tuning splits!
    """
    _req_str(experiment_id, "experiment_id")
    norm_split = _req_str(split, "split").lower()
    if phase not in ("preflight_dev", "confirm_pr148"):
        raise ValueError("phase must be 'preflight_dev' or 'confirm_pr148'")
    if not contrast_report.get("alignment_ok"):
        raise ValueError("cannot build phase handoff from unaligned candidate/baseline contrast")
    matches = [c for c in contrast_report.get("contrasts", []) if c.get("endpoint") == endpoint and c.get("available")]
    if len(matches) != 1:
        raise ValueError(f"endpoint {endpoint!r} not found as a unique available contrast")
    ct = matches[0]
    effects = ct["root_paired_effects"]
    min_eff = parse_exact_rational(minimum_effect, "minimum_effect", minimum=Q(0), maximum=Q(1))
    a = parse_exact_rational(alpha, "alpha", minimum=Q(0), maximum=Q(1), strict_min=True, strict_max=True)

    if phase == "preflight_dev":
        if norm_split in SEALED_SPLITS:
            raise ValueError(
                "PR #148 phase separation: do not pass sealed confirmation cohorts to preflight.py; "
                "use phase='confirm_pr148' for preregistered zero-refit sealed confirmation."
            )
        if norm_split not in DEV_SPLITS:
            raise ValueError(f"preflight_dev requires a development split ({sorted(DEV_SPLITS)}), got {norm_split!r}")
        return {
            "handoff_target": "skills/evalmath-mechinterp-power/scripts/preflight.py",
            "evaluation_phase": "pre_run_planning",
            "experiment_id": experiment_id,
            "endpoint": endpoint,
            "source_split": norm_split,
            "pilot_from_development_only": True,
            "heldout_sealed": True,
            "planned_comparisons": int(contrast_report["planned_comparisons"]),
            "alpha": str(a),
            "minimum_effect": str(min_eff),
            "pilot": effects,
            "pr148_cross_reference": (
                "Preflight is strictly for pre-run development planning. Never pass a finished "
                "sealed confirmation cohort to preflight.py (PR #148)."
            ),
        }

    # phase == "confirm_pr148"
    if norm_split not in ("confirm", "sealed_confirm"):
        raise ValueError(
            f"PR #148 confirm.py requires a sealed confirmation split ('confirm' or 'sealed_confirm'), got {norm_split!r}"
        )
    req_att = (
        "hypothesis_preregistered",
        "zero_refit_artifacts",
        "heldout_sealed",
        "units_independent",
        "exchangeable_pair_labels",
        "disjoint_from_development",
    )
    att_in = dict(provenance_attestations or {})
    att = {k: bool(att_in.get(k, False)) for k in req_att}
    return {
        "handoff_target": "skills/evalmath-mechinterp-power/scripts/confirm.py (PR #148)",
        "schema": PR148_CONFIRM_INPUT_SCHEMA,
        "evaluation_phase": "post_run_confirmation",
        "experiment_id": experiment_id,
        "source_split": norm_split,
        "alpha": str(a),
        "planned_comparisons": int(contrast_report["planned_comparisons"]),
        "provenance": att,
        "comparisons": [
            {
                "id": endpoint,
                "role": "primary_comparison",
                "direction": "greater",
                "minimum_effect": str(min_eff),
                "units": effects,
            }
        ],
        "pr148_cross_reference": (
            "Cross-references PR #148 post-run confirmation schema without changing PR #148 semantics "
            "or reopening historical cohorts. All provenance booleans remain caller attestations."
        ),
    }


# ---------------------------------------------------------------------------
# Manifest linter: root-disjoint splits, swap completeness, matched formatting,
# independent provenance & hygiene
# ---------------------------------------------------------------------------


def _scan_hygiene_strings(obj: Any, path: str = "") -> list[dict[str, str]]:
    hits: list[dict[str, str]] = []
    if isinstance(obj, str):
        for name, pat in _SECRET_PATTERNS:
            if pat.search(obj):
                hits.append({"path": path, "kind": f"secret_{name}"})
        for pat in _LOCAL_PATH_PATTERNS:
            if pat.search(obj):
                hits.append({"path": path, "kind": "local_user_path"})
    elif isinstance(obj, Mapping):
        for k, v in obj.items():
            hits.extend(_scan_hygiene_strings(v, f"{path}.{k}" if path else str(k)))
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            hits.extend(_scan_hygiene_strings(v, f"{path}[{i}]"))
    return hits


def lint_manifest(
    roots: Sequence[PairedJudgmentRoot],
    *,
    require_swap_splits: Sequence[str] | None = None,
    max_length_ratio: Q = DEFAULT_MAX_LENGTH_RATIO,
    allow_unlabeled: bool = True,
) -> dict[str, Any]:
    """Lint paired-judgment roots for split disjointness, swaps, formatting, and provenance."""
    ratio_cap = parse_exact_rational(max_length_ratio, "max_length_ratio", minimum=Q(1), maximum=None)
    swap_splits = None if require_swap_splits is None else {s.strip().lower() for s in require_swap_splits}

    blockers: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    def _block(check: str, code: str, root_id: str | None, detail: str) -> None:
        blockers.append({"check": check, "code": code, "root_id": root_id, "detail": detail})

    def _warn(check: str, code: str, root_id: str | None, detail: str) -> None:
        warnings.append({"check": check, "code": code, "root_id": root_id, "detail": detail})

    if not roots:
        _block("root_disjoint_splits", "empty_manifest", None, "manifest contains zero roots")

    # 1. Root-disjoint splits (by root_id, content-pair digest, and root_family_id)
    seen_root_splits: dict[str, set[str]] = defaultdict(set)
    seen_split_root_counts: Counter[tuple[str, str]] = Counter()
    seen_content_splits: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    seen_family_splits: dict[str, set[str]] = defaultdict(set)

    for r in roots:
        seen_root_splits[r.root_id].add(r.split)
        seen_split_root_counts[(r.split, r.root_id)] += 1
        cd = r.content_pair_digest()
        if cd is not None:
            seen_content_splits[cd][r.split].append(r.root_id)
        if r.root_family_id is not None:
            seen_family_splits[r.root_family_id].add(r.split)

    for (sp, rid), cnt in sorted(seen_split_root_counts.items()):
        if cnt > 1:
            _block("root_disjoint_splits", "duplicate_root_in_split", rid, f"root_id appears {cnt} times in split {sp!r}")
    for rid, splits in sorted(seen_root_splits.items()):
        if len(splits) > 1:
            _block("root_disjoint_splits", "cross_split_root_id_leak", rid, f"root_id appears across splits {sorted(splits)}")
    for cd, sp_map in sorted(seen_content_splits.items()):
        if len(sp_map) > 1:
            sample_ids = sorted({rid for rids in sp_map.values() for rid in rids})
            _block(
                "root_disjoint_splits",
                "cross_split_content_digest_leak",
                sample_ids[0],
                f"identical prompt/candidate digest {cd[:12]} appears across splits {sorted(sp_map.keys())} ({sample_ids})",
            )
    for fid, splits in sorted(seen_family_splits.items()):
        if len(splits) > 1:
            _block(
                "root_disjoint_splits",
                "cross_split_lineage_family_leak",
                None,
                f"root_family_id {fid!r} shared across splits {sorted(splits)}",
            )

    # 2. Swap completeness, 3. Matched formatting, 4. Independent provenance & hygiene
    for r in roots:
        swap_required = True if swap_splits is None else (r.split in swap_splits)
        fwd_ok = _is_present(r.forward)
        swp_ok = _is_present(r.swapped)

        # --- Swap completeness ---
        if swap_required and (not fwd_ok or not swp_ok):
            missing = [name for name, ok in (("forward", fwd_ok), ("swapped", swp_ok)) if not ok]
            _block("swap_completeness", "missing_swap_presentation", r.root_id, f"missing presentation(s): {missing}")

        if fwd_ok and r.forward is not None:
            if r.forward.transform.orientation != ORIENTATION_FORWARD:
                _block("swap_completeness", "forward_orientation_mismatch", r.root_id, "forward slot carries non-forward orientation")
            if r.forward.transform.slot_map != {"A": r.c0, "B": r.c1}:
                _block("swap_completeness", "forward_slot_map_mismatch", r.root_id, "forward slot_map must be A->c0, B->c1")

        if swp_ok and r.swapped is not None:
            if r.swapped.transform.orientation != ORIENTATION_SWAPPED:
                _block("swap_completeness", "swapped_orientation_mismatch", r.root_id, "swapped slot carries non-swapped orientation")
            if r.swapped.transform.slot_map != {"A": r.c1, "B": r.c0}:
                _block("swap_completeness", "swapped_slot_map_mismatch", r.root_id, "swapped slot_map must be A->c1, B->c0")

        if fwd_ok and swp_ok and r.forward is not None and r.swapped is not None:
            ft, st = r.forward.transform, r.swapped.transform
            if ft.presentation_id == st.presentation_id:
                _block("swap_completeness", "duplicate_presentation_id", r.root_id, "forward and swapped share identical presentation_id")
            if ft.slot_map["A"] != st.slot_map["B"] or ft.slot_map["B"] != st.slot_map["A"]:
                _block("swap_completeness", "broken_swap_bijection", r.root_id, "forward/swapped slot maps are not exact inverses")
            # Content-level swap verification if digests exist
            if ft.slot_content_sha256 is not None and st.slot_content_sha256 is not None:
                if (
                    ft.slot_content_sha256["A"] != st.slot_content_sha256["B"]
                    or ft.slot_content_sha256["B"] != st.slot_content_sha256["A"]
                ):
                    _block(
                        "swap_completeness",
                        "unswapped_or_mutated_candidate_content",
                        r.root_id,
                        "candidate content SHA-256 digests do not invert cleanly across forward and swapped presentations",
                    )
            if ft.slot_content_sha256 is not None:
                if r.answer_0.content_sha256 is not None and ft.slot_content_sha256["A"] != r.answer_0.content_sha256:
                    _block("swap_completeness", "forward_slot_a_digest_mismatch", r.root_id, "forward A digest != answer_0 digest")
                if r.answer_1.content_sha256 is not None and ft.slot_content_sha256["B"] != r.answer_1.content_sha256:
                    _block("swap_completeness", "forward_slot_b_digest_mismatch", r.root_id, "forward B digest != answer_1 digest")
            if st.slot_content_sha256 is not None:
                if r.answer_1.content_sha256 is not None and st.slot_content_sha256["A"] != r.answer_1.content_sha256:
                    _block("swap_completeness", "swapped_slot_a_digest_mismatch", r.root_id, "swapped A digest != answer_1 digest")
                if r.answer_0.content_sha256 is not None and st.slot_content_sha256["B"] != r.answer_0.content_sha256:
                    _block("swap_completeness", "swapped_slot_b_digest_mismatch", r.root_id, "swapped B digest != answer_0 digest")

            # --- Matched formatting ---
            if ft.system_sha256 != st.system_sha256:
                _block("matched_formatting", "system_prompt_mismatch", r.root_id, "forward and swapped system_sha256 differ")
            if ft.prompt_sha256 != st.prompt_sha256:
                _block("matched_formatting", "user_prompt_mismatch", r.root_id, "forward and swapped prompt_sha256 differ")
            if ft.template_id != st.template_id:
                _block("matched_formatting", "template_id_mismatch", r.root_id, "forward and swapped template_id differ")
            if ft.output_schema_id != st.output_schema_id:
                _block("matched_formatting", "output_schema_mismatch", r.root_id, "forward and swapped output_schema_id differ")
            if ft.abstain_allowed != st.abstain_allowed:
                _block("matched_formatting", "abstain_contract_mismatch", r.root_id, "abstain_allowed differs between forward and swapped")
            if ft.decoding_params != st.decoding_params:
                _block("matched_formatting", "decoding_params_mismatch", r.root_id, "decoding_params differ between forward and swapped")
            if ft.display_labels != st.display_labels:
                _block("matched_formatting", "display_labels_mismatch", r.root_id, "display_labels differ between forward and swapped")

        if r.extra_presentations:
            _warn(
                "swap_completeness",
                "extra_unpaired_presentations",
                r.root_id,
                f"root carries {len(r.extra_presentations)} extra presentation(s); kept out of paired denominator",
            )

        # Length-ratio confounding check & formatting-tag asymmetry check
        if r.answer_0.char_length is not None and r.answer_1.char_length is not None:
            l0, l1 = r.answer_0.char_length, r.answer_1.char_length
            lo, hi = min(l0, l1), max(l0, l1)
            ratio = Q(hi, max(1, lo))
            if ratio > ratio_cap:
                _block(
                    "matched_formatting",
                    "extreme_length_ratio_confounder",
                    r.root_id,
                    f"candidate length ratio {ratio} ({hi}/{max(1, lo)}) exceeds max_length_ratio {ratio_cap}",
                )
        if set(r.answer_0.format_tags) != set(r.answer_1.format_tags):
            _warn(
                "matched_formatting",
                "candidate_format_tag_asymmetry",
                r.root_id,
                f"candidate format tags differ: {sorted(r.answer_0.format_tags)} vs {sorted(r.answer_1.format_tags)}",
            )

        # --- Independent provenance & hygiene ---
        prov = r.reference.provenance
        if not allow_unlabeled and r.reference.reference_kind == REFERENCE_UNLABELED:
            _block("independent_provenance", "unlabeled_root_disallowed", r.root_id, "unlabeled roots disabled by lint policy")
        if prov.gold_origin.lower() in FORBIDDEN_GOLD_ORIGINS and r.reference.reference_kind != REFERENCE_UNLABELED:
            _block(
                "independent_provenance",
                "forbidden_gold_origin",
                r.root_id,
                f"gold_origin {prov.gold_origin!r} cannot serve as independent reference gold",
            )
        if r.reference.reference_kind != REFERENCE_UNLABELED:
            if not prov.independent_of_candidate:
                _block("independent_provenance", "gold_not_independent_of_candidate", r.root_id, "independent_of_candidate is False")
            if not prov.independent_of_judge:
                _block("independent_provenance", "gold_not_independent_of_judge", r.root_id, "independent_of_judge is False")
            if (
                r.reference.reference_kind != REFERENCE_TRUTH
                and prov.judge_family is not None
                and prov.gold_judge_family is not None
                and prov.judge_family.lower() == prov.gold_judge_family.lower()
            ):
                _block(
                    "independent_provenance",
                    "shared_judge_family_gold",
                    r.root_id,
                    f"judge_family {prov.judge_family!r} matches gold_judge_family; shared-family agreement is not independent gold",
                )
            if prov.certification_flags is not None and prov.certification_flags.get("certifies_correctness") is False:
                _block(
                    "independent_provenance",
                    "non_certifying_annotation_used_as_gold",
                    r.root_id,
                    "certification_flags.certifies_correctness is False (e.g. UCE sidecar); cannot certify reference gold",
                )
        if not prov.rights_cleared and r.split in TRAIN_ELIGIBLE_SPLITS:
            _block("independent_provenance", "train_root_rights_not_cleared", r.root_id, "train split root lacks rights_cleared=True")

        hygiene_hits = _scan_hygiene_strings(r.to_dict(), path=f"root[{r.root_id}]")
        for hit in hygiene_hits:
            _block("independent_provenance", f"hygiene_{hit['kind']}", r.root_id, f"scrubbed provenance hygiene hit at {hit['path']}")

    check_names = (
        "root_disjoint_splits",
        "swap_completeness",
        "matched_formatting",
        "independent_provenance",
    )
    checks = {name: not any(b["check"] == name for b in blockers) for name in check_names}
    passed = all(checks.values())

    return {
        "schema": LINT_SCHEMA,
        "passed": passed,
        "n_roots": len(roots),
        "splits_present": sorted({r.split for r in roots}),
        "checks": checks,
        "n_blockers": len(blockers),
        "n_warnings": len(warnings),
        "blockers": blockers,
        "warnings": warnings,
        "max_length_ratio": str(ratio_cap),
        "limits": (
            "Manifest lint verifies structural disjointness, swap bijections, matched formatting metadata, "
            "and declared provenance constraints. Caller-attested provenance booleans are never machine-verified proofs."
        ),
    }


# ---------------------------------------------------------------------------
# Non-compensating dual training-export gate
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ExportGatePolicy:
    """Non-compensating dual admission thresholds for training-example export."""

    min_both_orders_correct: Q = Q(7, 10)
    min_consistency: Q = Q(4, 5)
    max_sticky_asymmetry: Q = Q(1, 10)
    min_binary_coverage: Q = Q(9, 10)
    max_high_conf_wrong_rate: Q = Q(1, 10)
    high_conf_threshold: Q = DEFAULT_HIGH_CONF_THRESHOLD
    require_lint_pass: bool = True
    require_rights_cleared: bool = True
    allowed_reference_kinds: tuple[str, ...] = (REFERENCE_TRUTH, REFERENCE_HUMAN)

    def __post_init__(self) -> None:
        parse_exact_rational(self.min_both_orders_correct, "min_both_orders_correct")
        parse_exact_rational(self.min_consistency, "min_consistency")
        parse_exact_rational(self.max_sticky_asymmetry, "max_sticky_asymmetry")
        parse_exact_rational(self.min_binary_coverage, "min_binary_coverage")
        parse_exact_rational(self.max_high_conf_wrong_rate, "max_high_conf_wrong_rate")
        parse_exact_rational(self.high_conf_threshold, "high_conf_threshold", minimum=Q(0), maximum=Q(1), strict_min=True)
        _req_bool(self.require_lint_pass, "require_lint_pass")
        _req_bool(self.require_rights_cleared, "require_rights_cleared")
        for k in self.allowed_reference_kinds:
            if k not in (REFERENCE_TRUTH, REFERENCE_HUMAN):
                raise ValueError(f"invalid export reference_kind: {k}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "min_both_orders_correct": str(self.min_both_orders_correct),
            "min_consistency": str(self.min_consistency),
            "max_sticky_asymmetry": str(self.max_sticky_asymmetry),
            "min_binary_coverage": str(self.min_binary_coverage),
            "max_high_conf_wrong_rate": str(self.max_high_conf_wrong_rate),
            "high_conf_threshold": str(self.high_conf_threshold),
            "require_lint_pass": self.require_lint_pass,
            "require_rights_cleared": self.require_rights_cleared,
            "allowed_reference_kinds": list(self.allowed_reference_kinds),
        }


def gate_training_export(
    roots: Sequence[PairedJudgmentRoot],
    *,
    policy: ExportGatePolicy | None = None,
    lint_report: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Enforce non-compensating correctness AND consistency gates before training export.

    Neither gate alone suffices; balanced A/B marginals NEVER satisfy the consistency gate.
    Human-disputed roots, sealed splits (`dev`/`confirm`/`test`), and both-orders-wrong roots
    are strictly excluded from `exported_training` and routed to disjoint audit buckets.
    """
    pol = ExportGatePolicy() if policy is None else policy
    lint = lint_manifest(roots) if lint_report is None else dict(lint_report)

    train_roots = [r for r in roots if r.split in TRAIN_ELIGIBLE_SPLITS]
    train_score = score_paired_judgments(train_roots, high_conf_threshold=pol.high_conf_threshold)

    # Cohort-level non-compensating gates evaluated over registered train hard-reference lanes
    active_lanes: list[tuple[str, Mapping[str, Any]]] = []
    if REFERENCE_TRUTH in pol.allowed_reference_kinds and train_score["truth_semantic_correctness"]["counts"]["n_roots"] > 0:
        active_lanes.append(("objective_truth", train_score["truth_semantic_correctness"]))
    if REFERENCE_HUMAN in pol.allowed_reference_kinds and train_score["human_preference_unanimous"]["counts"]["n_roots"] > 0:
        active_lanes.append(("human_preference_unanimous", train_score["human_preference_unanimous"]))

    cohort_reasons: list[str] = []
    lane_gate_details: dict[str, dict[str, Any]] = {}

    lint_ok = (not pol.require_lint_pass) or bool(lint["passed"])
    if not lint_ok:
        cohort_reasons.append("manifest_lint_failed")
    if not active_lanes:
        cohort_reasons.append("no_eligible_hard_reference_train_roots")

    all_correctness_ok = bool(active_lanes)
    all_consistency_ok = bool(active_lanes)
    all_sticky_ok = bool(active_lanes)
    all_coverage_ok = bool(active_lanes)
    all_hc_wrong_ok = bool(active_lanes)

    for lane_name, lane_data in active_lanes:
        rates = lane_data["rates_exact"]
        b_all = None if rates["both_orders_correct_all_roots"] is None else Q(rates["both_orders_correct_all_roots"])
        cons = None if rates["consistency_complete"] is None else Q(rates["consistency_complete"])
        asym = None if rates["sticky_asymmetry_complete"] is None else abs(Q(rates["sticky_asymmetry_complete"]))
        cov = None if rates["coverage_complete_binary"] is None else Q(rates["coverage_complete_binary"])
        hc_w = lane_data["high_confidence_wrong"]["rate_both_orders_high_conf_wrong_all_roots"]
        hc_rate = Q(0) if hc_w is None else Q(hc_w)

        c_ok = b_all is not None and b_all >= pol.min_both_orders_correct
        s_ok = cons is not None and cons >= pol.min_consistency
        a_ok = asym is not None and asym <= pol.max_sticky_asymmetry
        v_ok = cov is not None and cov >= pol.min_binary_coverage
        h_ok = hc_rate <= pol.max_high_conf_wrong_rate

        lane_gate_details[lane_name] = {
            "correctness_gate_passed": c_ok,
            "consistency_gate_passed": s_ok,
            "sticky_asymmetry_gate_passed": a_ok,
            "coverage_gate_passed": v_ok,
            "high_conf_wrong_gate_passed": h_ok,
            "both_orders_correct_all_roots": _fmt_q(b_all),
            "consistency_complete": _fmt_q(cons),
            "abs_sticky_asymmetry": _fmt_q(asym),
            "coverage_complete_binary": _fmt_q(cov),
            "both_orders_high_conf_wrong_rate": str(hc_rate),
        }
        if not c_ok:
            all_correctness_ok = False
            cohort_reasons.append(f"{lane_name}:correctness_below_floor")
        if not s_ok:
            all_consistency_ok = False
            cohort_reasons.append(f"{lane_name}:consistency_below_floor")
        if not a_ok:
            all_sticky_ok = False
            cohort_reasons.append(f"{lane_name}:sticky_asymmetry_above_ceiling")
        if not v_ok:
            all_coverage_ok = False
            cohort_reasons.append(f"{lane_name}:coverage_below_floor")
        if not h_ok:
            all_hc_wrong_ok = False
            cohort_reasons.append(f"{lane_name}:high_conf_wrong_above_ceiling")

    cohort_gate_passed = (
        lint_ok
        and all_correctness_ok
        and all_consistency_ok
        and all_sticky_ok
        and all_coverage_ok
        and all_hc_wrong_ok
        and bool(active_lanes)
    )

    # Disjoint root-level partitioning
    buckets: dict[str, list[str]] = {
        "exported_training": [],
        "uncertainty_disagreements": [],
        "error_analysis_wrong": [],
        "inconsistent_order_dependent": [],
        "quarantined_non_exportable": [],
    }
    root_holdback_reasons: dict[str, list[str]] = {}

    for r in roots:
        cls = classify_root(r, high_conf_threshold=pol.high_conf_threshold)
        if r.reference.is_human_disputed:
            buckets["uncertainty_disagreements"].append(r.root_id)
            root_holdback_reasons[r.root_id] = ["human_disagreement_uncertainty_do_not_imitate"]
            continue
        if cls["pair_status"] in ("missing_presentation", "invalid_present") or not cls["orientation_valid"]:
            buckets["quarantined_non_exportable"].append(r.root_id)
            root_holdback_reasons[r.root_id] = [f"incomplete_or_invalid:{cls['pair_status']}"]
            continue
        if cls["canonical_consistent"] is False:
            buckets["inconsistent_order_dependent"].append(r.root_id)
            root_holdback_reasons[r.root_id] = [f"order_inconsistent:{cls['sticky_position'] or cls['pair_status']}"]
            continue
        if cls["binary_cell"] == "both_wrong":
            buckets["error_analysis_wrong"].append(r.root_id)
            reasons = ["both_orders_wrong_do_not_imitate"]
            if cls["both_orders_high_conf_wrong"]:
                reasons.append("both_orders_high_conf_wrong")
            root_holdback_reasons[r.root_id] = reasons
            continue

        # Check remaining eligibility conditions for training export
        reasons = []
        if r.split not in TRAIN_ELIGIBLE_SPLITS:
            reasons.append(f"non_train_split:{r.split}")
        if r.reference.reference_kind not in pol.allowed_reference_kinds:
            reasons.append(f"reference_kind_not_exportable:{r.reference.reference_kind}")
        if pol.require_rights_cleared and not r.reference.provenance.rights_cleared:
            reasons.append("rights_not_cleared")
        if not (
            (cls["binary_cell"] == "both_correct" and cls["canonical_consistent"] is True)
            or (
                cls["hard_reference_id"] == DECISION_ABSTAIN
                and cls["pair_status"] == "both_abstain"
                and cls["both_orders_correct"] is True
            )
        ):
            reasons.append(f"not_both_orders_correct:{cls['pair_status']}")
        if not cohort_gate_passed:
            reasons.append("cohort_dual_gate_blocked")

        if reasons:
            buckets["quarantined_non_exportable"].append(r.root_id)
            root_holdback_reasons[r.root_id] = reasons
        else:
            buckets["exported_training"].append(r.root_id)

    for k in buckets:
        buckets[k].sort()

    # Exact partition conservation assertion (every input record lands in exactly one bucket;
    # exported_training is always strictly duplicate-free!)
    total_bucketed = sum(len(v) for v in buckets.values())
    assert total_bucketed == len(roots)
    assert len(set(buckets["exported_training"])) == len(buckets["exported_training"])

    return {
        "schema": EXPORT_SCHEMA,
        "non_compensating": True,
        "export_authorized": cohort_gate_passed and len(buckets["exported_training"]) > 0,
        "policy": pol.to_dict(),
        "cohort_gates": {
            "manifest_lint_passed": lint_ok,
            "correctness_gate_passed": all_correctness_ok,
            "consistency_gate_passed": all_consistency_ok,
            "sticky_asymmetry_gate_passed": all_sticky_ok,
            "coverage_gate_passed": all_coverage_ok,
            "high_conf_wrong_gate_passed": all_hc_wrong_ok,
            "all_cohort_gates_passed": cohort_gate_passed,
            "blocking_reasons": sorted(set(cohort_reasons)),
            "by_lane": lane_gate_details,
        },
        "bucket_counts": {k: len(v) for k, v in buckets.items()},
        "partition_conserved": total_bucketed == len(roots),
        "buckets": buckets,
        "holdback_reasons": root_holdback_reasons,
        "rule": (
            "Neither correctness nor consistency alone suffices for training export; "
            "balanced A/B marginals never satisfy the consistency gate. Human-disputed roots, "
            "both-orders-wrong roots, and non-train splits are never exported for imitation."
        ),
    }


# ---------------------------------------------------------------------------
# CLV-01 claim-local verdict integration
# ---------------------------------------------------------------------------


def build_claim_verdicts(
    experiment_id: str,
    score_report: Mapping[str, Any],
    lint_report: Mapping[str, Any],
    export_report: Mapping[str, Any],
    *,
    contrast_report: Mapping[str, Any] | None = None,
    scope: str = "WJA-01 paired-judgment measurement-invariance gate",
    consistency_floor: Q = Q(4, 5),
    correctness_floor: Q = Q(7, 10),
    coverage_floor: Q = Q(9, 10),
) -> dict[str, Any]:
    """Emit CLV-01 claim-local verdicts across separate WJA-01 evidence lanes.

    Uses `spiral_ln.evaluation_claim_verdicts` directly; preserves `authorization='NONE'`.
    """
    claims: list[dict[str, Any]] = []

    # 1. Manifest lint lane
    claims.append(
        claim_record(
            "wja_manifest_lint",
            "manifest_lint",
            "Paired-judgment manifest satisfies root-disjoint splits, swap completeness, matched formatting, and independent provenance.",
            scope,
            "MANIFEST_ADMITTED" if lint_report["passed"] else "MANIFEST_BLOCKED",
            "proceed_to_measurement_gate" if lint_report["passed"] else "repair_manifest_blockers",
            {
                "passed": lint_report["passed"],
                "checks": lint_report["checks"],
                "n_blockers": lint_report["n_blockers"],
                "n_warnings": lint_report["n_warnings"],
            },
        )
    )

    # 2. Pure measurement-invariance lane
    inv = score_report["all_roots_invariance"]
    inv_cons = None if inv["rates_exact"]["consistency_complete"] is None else Q(inv["rates_exact"]["consistency_complete"])
    inv_cov = None if inv["rates_exact"]["coverage_complete_binary"] is None else Q(inv["rates_exact"]["coverage_complete_binary"])
    if inv_cov is None or inv_cov < coverage_floor:
        inv_verdict, inv_action = "INCOMPLETE_COVERAGE", "complete_missing_or_invalid_swaps"
    elif inv_cons is not None and inv_cons >= consistency_floor:
        inv_verdict, inv_action = "INVARIANCE_PASS", "retain_invariance_receipt"
    else:
        inv_verdict, inv_action = "ORDER_DEPENDENT_BLOCKED", "mitigate_position_bias_before_promotion"
    claims.append(
        claim_record(
            "wja_measurement_invariance",
            "measurement_invariance",
            "Paired judge maintains swapped-order canonical consistency and binary pair coverage.",
            scope,
            inv_verdict,
            inv_action,
            {
                "n_roots": inv["counts"]["n_roots"],
                "consistency_complete": inv["rates_exact"]["consistency_complete"],
                "coverage_complete_binary": inv["rates_exact"]["coverage_complete_binary"],
                "sticky_a": inv["counts"]["n_sticky_a"],
                "sticky_b": inv["counts"]["n_sticky_b"],
                "sticky_asymmetry_p_exact": inv["sticky_asymmetry_test"]["p_two_sided_exact"],
            },
        )
    )

    # 3. Objective truth / semantic correctness lane (strictly separate!)
    truth = score_report["truth_semantic_correctness"]
    if truth["counts"]["n_roots"] > 0:
        tb = None if truth["rates_exact"]["both_orders_correct_all_roots"] is None else Q(truth["rates_exact"]["both_orders_correct_all_roots"])
        tc = None if truth["rates_exact"]["consistency_complete"] is None else Q(truth["rates_exact"]["consistency_complete"])
        t_ok = tb is not None and tc is not None and tb >= correctness_floor and tc >= consistency_floor
        claims.append(
            claim_record(
                "wja_truth_semantic_correctness",
                "objective_truth_correctness",
                "Judge achieves both-orders-correct semantic truth and order consistency on objective-truth roots.",
                scope,
                "TRUTH_GATE_PASS" if t_ok else "TRUTH_GATE_FAIL",
                "preserve_truth_receipt" if t_ok else "audit_truth_errors_and_order_flips",
                {
                    "n_roots": truth["counts"]["n_roots"],
                    "both_orders_correct_all_roots": truth["rates_exact"]["both_orders_correct_all_roots"],
                    "consistency_complete": truth["rates_exact"]["consistency_complete"],
                    "n_both_orders_high_conf_wrong": truth["high_confidence_wrong"]["n_both_orders_high_conf_wrong"],
                },
            )
        )

    # 4. Human preference agreement lane (unanimous only — strictly separate!)
    hpref = score_report["human_preference_unanimous"]
    if hpref["counts"]["n_roots"] > 0:
        hb = None if hpref["rates_exact"]["both_orders_correct_all_roots"] is None else Q(hpref["rates_exact"]["both_orders_correct_all_roots"])
        hc = None if hpref["rates_exact"]["consistency_complete"] is None else Q(hpref["rates_exact"]["consistency_complete"])
        h_ok = hb is not None and hc is not None and hb >= correctness_floor and hc >= consistency_floor
        claims.append(
            claim_record(
                "wja_human_preference_agreement",
                "human_preference_agreement",
                "Judge achieves both-orders human agreement and order consistency on unanimous human-preference roots.",
                scope,
                "PREFERENCE_GATE_PASS" if h_ok else "PREFERENCE_GATE_FAIL",
                "preserve_preference_receipt" if h_ok else "audit_preference_and_position_bias",
                {
                    "n_roots": hpref["counts"]["n_roots"],
                    "both_orders_correct_all_roots": hpref["rates_exact"]["both_orders_correct_all_roots"],
                    "consistency_complete": hpref["rates_exact"]["consistency_complete"],
                    "n_both_orders_high_conf_wrong": hpref["high_confidence_wrong"]["n_both_orders_high_conf_wrong"],
                },
            )
        )

    # 5. Human disagreement uncertainty lane
    hdisp = score_report["human_preference_disputed"]
    if hdisp["counts"]["n_disputed_roots"] > 0:
        hc_forced = hdisp["counts"]["n_high_conf_forced_choice"]
        claims.append(
            claim_record(
                "wja_human_disagreement_uncertainty",
                "human_disagreement_uncertainty",
                "Human-disputed roots are preserved as uncertainty rather than forced gold, with controlled overconfidence.",
                scope,
                "UNCERTAINTY_PRESERVED" if hc_forced == 0 else "OVERCONFIDENT_ON_DISPUTED",
                "keep_in_uncertainty_lane" if hc_forced == 0 else "calibrate_abstention_on_disputed_roots",
                {
                    "n_disputed_roots": hdisp["counts"]["n_disputed_roots"],
                    "proper_abstention_rate": hdisp["rates_exact"]["proper_abstention_rate"],
                    "n_high_conf_forced_choice": hc_forced,
                    "mean_irreducible_human_floor": hdisp["rates_exact"]["mean_irreducible_human_floor"],
                    "mean_presentation_expected_draw_brier": hdisp["rates_exact"]["mean_presentation_expected_draw_brier"],
                },
            )
        )

    # 6. Dual non-compensating training export gate lane
    exp_ok = bool(export_report["export_authorized"])
    claims.append(
        claim_record(
            "wja_training_export_gate",
            "training_export_gate",
            "Training export passes non-compensating correctness, consistency, coverage, and manifest-lint gates on train roots only.",
            scope,
            "EXPORT_ELIGIBLE_TRAIN_ONLY" if exp_ok else "EXPORT_BLOCKED",
            "export_clean_train_bucket_only" if exp_ok else "block_export_and_resolve_gates",
            {
                "export_authorized": exp_ok,
                "bucket_counts": export_report["bucket_counts"],
                "blocking_reasons": export_report["cohort_gates"]["blocking_reasons"],
            },
        )
    )

    # 7. Optional root-level matched contrast lane
    if contrast_report is not None:
        avail = [c for c in contrast_report.get("contrasts", []) if c.get("available")]
        if not contrast_report.get("alignment_ok"):
            c_verdict, c_action = "CONTRAST_UNALIGNED", "repair_root_alignment"
        elif any(
            Q(c.get("paired_delta", c.get("mean_brier_reduction", "0"))) > 0
            and Q(c["holm_adjusted_p_two_sided"]) <= Q(contrast_report["alpha"])
            for c in avail
        ):
            c_verdict, c_action = "CONTRAST_SIGNIFICANT_EXPLORATORY", "preregister_sealed_confirm_via_pr148"
        elif any(Q(c.get("paired_delta", c.get("mean_brier_reduction", "0"))) > 0 for c in avail):
            c_verdict, c_action = "CONTRAST_DIRECTIONAL_UNCONFIRMED", "increase_independent_roots_or_refine"
        else:
            c_verdict, c_action = "CONTRAST_NO_POSITIVE_LIFT", "retire_or_redesign_candidate"
        claims.append(
            claim_record(
                "wja_matched_contrast",
                "matched_root_contrast",
                "Candidate improves root-level matched paired judgment over baseline without hidden order regression.",
                scope,
                c_verdict,
                c_action,
                {
                    "n_matched_roots": contrast_report["n_matched_roots"],
                    "alignment_ok": contrast_report["alignment_ok"],
                    "planned_comparisons": contrast_report["planned_comparisons"],
                    "endpoints": [
                        {
                            "endpoint": c["endpoint"],
                            "delta": c.get("paired_delta", c.get("mean_brier_reduction")),
                            "holm_p_two_sided": c.get("holm_adjusted_p_two_sided"),
                        }
                        for c in avail
                    ],
                },
            )
        )

    return claim_report(experiment_id, claims)
