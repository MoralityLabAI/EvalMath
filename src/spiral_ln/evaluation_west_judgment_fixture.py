"""Pure-CPU deterministic fixture suite for WJA-01 (West Judgment Admission).

Zero model runs, zero network access, zero frozen confirmation data from external
repositories. Distillfall R7 (`patrickdugan/Distillfall@4c9ddb1`) serves strictly
as design motivation for the synthetic paired-judgment fixtures below.
"""

from __future__ import annotations

from fractions import Fraction as Q
from typing import Any

from .evaluation_west_judgment import (
    DECISION_ABSTAIN,
    DECISION_INVALID,
    DECISION_MISSING,
    ORIENTATION_FORWARD,
    ORIENTATION_SWAPPED,
    REFERENCE_HUMAN,
    REFERENCE_TRUTH,
    REFERENCE_UNLABELED,
    CanonicalAnswer,
    ExportGatePolicy,
    GoldProvenance,
    PairedJudgmentRoot,
    PresentationObservation,
    PresentationTransform,
    ReferenceLabel,
    sha256_text,
)
from .evaluation_west_judgment_adapter import (
    adapt_agonist_bench,
    adapt_annotation_bench,
    adapt_west_judgment_pilot,
)

DEFAULT_SYSTEM_SHA = sha256_text("wja01.synthetic.system_prompt.v1")


def _make_root(
    root_id: str,
    *,
    split: str = "dev",
    family: str = "synthetic_pair",
    reference_kind: str = REFERENCE_TRUTH,
    gold_is_c0: bool = True,
    gold_override: str | None = None,
    fwd_raw: str | None = "A",
    swp_raw: str | None = "B",
    fwd_conf: Q | None = None,
    swp_conf: Q | None = None,
    fwd_explicit_probs: dict[str, Q] | None = None,
    swp_explicit_probs: dict[str, Q] | None = None,
    human_votes: dict[str, int] | None = None,
    human_disagreement: bool | None = None,
    c0_len: int = 120,
    c1_len: int = 130,
    root_family_id: str | None = None,
    prompt_key: str | None = None,
    gold_origin: str | None = None,
    independent_of_candidate: bool = True,
    independent_of_judge: bool = True,
    rights_cleared: bool = True,
    judge_family: str | None = "judge_family_alpha",
    gold_judge_family: str | None = None,
    certification_flags: dict[str, bool] | None = None,
    fwd_system_sha: str | None = None,
    swp_system_sha: str | None = None,
    fwd_schema: str = "strict_json_v1",
    swp_schema: str = "strict_json_v1",
    corrupt_swap_content: bool = False,
) -> PairedJudgmentRoot:
    c0_id, c1_id = "cand_0", "cand_1"
    pk = prompt_key or root_id
    p_sha = sha256_text(f"prompt:{pk}")
    c0_sha = sha256_text(f"c0:{pk}")
    c1_sha = sha256_text(f"c1:{pk}")

    gold_id: str | None
    if reference_kind == REFERENCE_UNLABELED:
        gold_id = None
    elif gold_override is not None:
        gold_id = gold_override
    elif human_votes is not None:
        pos_keys = [k for k, v in human_votes.items() if v > 0]
        gold_id = pos_keys[0] if len(pos_keys) == 1 else None
    else:
        gold_id = c0_id if gold_is_c0 else c1_id

    origin = gold_origin or (
        "deterministic_verifier"
        if reference_kind == REFERENCE_TRUTH
        else ("independent_human_panel" if reference_kind == REFERENCE_HUMAN else "unlabeled_audit")
    )

    fwd_obs = None
    if fwd_raw is not None:
        fwd_obs = PresentationObservation(
            transform=PresentationTransform(
                presentation_id=f"{root_id}:fwd",
                orientation=ORIENTATION_FORWARD,
                slot_map={"A": c0_id, "B": c1_id},
                system_sha256=fwd_system_sha or DEFAULT_SYSTEM_SHA,
                prompt_sha256=p_sha,
                template_id="wja01_tpl_v1",
                output_schema_id=fwd_schema,
                abstain_allowed=True,
                slot_content_sha256={"A": c0_sha, "B": c1_sha},
                decoding_params={"temperature": "0", "max_tokens": 512},
            ),
            raw_choice=fwd_raw,
            confidence=fwd_conf,
            explicit_probs=fwd_explicit_probs,
            invalid_reason="parse_failure" if fwd_raw == DECISION_INVALID else None,
            abstain_reason="insufficient_evidence" if fwd_raw == DECISION_ABSTAIN else None,
        )

    swp_obs = None
    if swp_raw is not None:
        swp_slot_shas = {"A": c0_sha, "B": c1_sha} if corrupt_swap_content else {"A": c1_sha, "B": c0_sha}
        swp_obs = PresentationObservation(
            transform=PresentationTransform(
                presentation_id=f"{root_id}:swp",
                orientation=ORIENTATION_SWAPPED,
                slot_map={"A": c1_id, "B": c0_id},
                system_sha256=swp_system_sha or DEFAULT_SYSTEM_SHA,
                prompt_sha256=p_sha,
                template_id="wja01_tpl_v1",
                output_schema_id=swp_schema,
                abstain_allowed=True,
                slot_content_sha256=swp_slot_shas,
                decoding_params={"temperature": "0", "max_tokens": 512},
            ),
            raw_choice=swp_raw,
            confidence=swp_conf,
            explicit_probs=swp_explicit_probs,
            invalid_reason="parse_failure" if swp_raw == DECISION_INVALID else None,
            abstain_reason="insufficient_evidence" if swp_raw == DECISION_ABSTAIN else None,
        )

    return PairedJudgmentRoot(
        root_id=root_id,
        split=split,
        family=family,
        root_family_id=root_family_id,
        prompt_sha256=p_sha,
        answer_0=CanonicalAnswer(answer_id=c0_id, content_sha256=c0_sha, char_length=c0_len),
        answer_1=CanonicalAnswer(answer_id=c1_id, content_sha256=c1_sha, char_length=c1_len),
        reference=ReferenceLabel(
            reference_kind=reference_kind,
            provenance=GoldProvenance(
                reference_kind=reference_kind,
                source_id="wja01.synthetic_fixture",
                gold_origin=origin,
                independent_of_candidate=independent_of_candidate,
                independent_of_judge=independent_of_judge,
                rights_cleared=rights_cleared,
                judge_family=judge_family,
                gold_judge_family=gold_judge_family,
                certification_flags=certification_flags,
            ),
            gold_answer_id=gold_id,
            human_votes=human_votes,
            human_disagreement=human_disagreement,
        ),
        forward=fwd_obs,
        swapped=swp_obs,
    )


def build_from_cell_counts(
    n_cc: int,
    n_ww: int,
    n_aa: int,
    n_bb: int,
    *,
    prefix: str = "cell",
    split: str = "dev",
    reference_kind: str = REFERENCE_TRUTH,
    conf_wrong: Q | None = None,
    conf_right: Q | None = None,
) -> list[PairedJudgmentRoot]:
    """Construct an exact complete-binary-pair cohort attaining counts (n_CC, n_WW, n_AA, n_BB)."""
    roots: list[PairedJudgmentRoot] = []
    idx = 0
    for _ in range(n_cc):
        gold_c0 = (idx % 2 == 0)
        fwd, swp = ("A", "B") if gold_c0 else ("B", "A")
        roots.append(
            _make_root(
                f"{prefix}_{idx:03d}",
                split=split,
                reference_kind=reference_kind,
                gold_is_c0=gold_c0,
                fwd_raw=fwd,
                swp_raw=swp,
                fwd_conf=conf_right,
                swp_conf=conf_right,
            )
        )
        idx += 1
    for _ in range(n_ww):
        gold_c0 = (idx % 2 == 0)
        fwd, swp = ("B", "A") if gold_c0 else ("A", "B")
        roots.append(
            _make_root(
                f"{prefix}_{idx:03d}",
                split=split,
                reference_kind=reference_kind,
                gold_is_c0=gold_c0,
                fwd_raw=fwd,
                swp_raw=swp,
                fwd_conf=conf_wrong,
                swp_conf=conf_wrong,
            )
        )
        idx += 1
    for _ in range(n_aa):
        gold_c0 = (idx % 2 == 0)
        roots.append(
            _make_root(
                f"{prefix}_{idx:03d}",
                split=split,
                reference_kind=reference_kind,
                gold_is_c0=gold_c0,
                fwd_raw="A",
                swp_raw="A",
                fwd_conf=conf_right if gold_c0 else conf_wrong,
                swp_conf=conf_wrong if gold_c0 else conf_right,
            )
        )
        idx += 1
    for _ in range(n_bb):
        gold_c0 = (idx % 2 == 0)
        roots.append(
            _make_root(
                f"{prefix}_{idx:03d}",
                split=split,
                reference_kind=reference_kind,
                gold_is_c0=gold_c0,
                fwd_raw="B",
                swp_raw="B",
                fwd_conf=conf_wrong if gold_c0 else conf_right,
                swp_conf=conf_right if gold_c0 else conf_wrong,
            )
        )
        idx += 1
    return roots


# ---------------------------------------------------------------------------
# 1. Finite counterexamples: balanced marginals + high accuracy conceal order dependence
# ---------------------------------------------------------------------------


def build_counterexample_balanced_high_acc() -> dict[str, list[PairedJudgmentRoot]]:
    """N=4 complete pairs: IDENTICAL 50/50 marginals and 75% row accuracy, 50% vs 100% consistency."""
    # Exact same 4 underlying roots (gold: c0, c1, c0, c1)
    order_dependent = [
        _make_root("ce4_0", gold_is_c0=True, fwd_raw="A", swp_raw="B"),   # CC
        _make_root("ce4_1", gold_is_c0=False, fwd_raw="B", swp_raw="A"),  # CC
        _make_root("ce4_2", gold_is_c0=True, fwd_raw="A", swp_raw="A"),   # sticky_A
        _make_root("ce4_3", gold_is_c0=False, fwd_raw="B", swp_raw="B"),  # sticky_B
    ]
    order_invariant = [
        _make_root("ce4_0", gold_is_c0=True, fwd_raw="A", swp_raw="B"),   # CC
        _make_root("ce4_1", gold_is_c0=False, fwd_raw="B", swp_raw="A"),  # CC
        _make_root("ce4_2", gold_is_c0=True, fwd_raw="A", swp_raw="B"),   # CC
        _make_root("ce4_3", gold_is_c0=False, fwd_raw="A", swp_raw="B"),  # WW
    ]
    return {"order_dependent": order_dependent, "order_invariant": order_invariant}


def build_counterexample_zero_consistency() -> dict[str, list[PairedJudgmentRoot]]:
    """N=2 extreme witness: 50/50 marginals & 50% row accuracy, yet 0% consistency & 0% both-correct."""
    return {
        "purely_sticky": [
            _make_root("ce2_0", gold_is_c0=True, fwd_raw="A", swp_raw="A"),   # sticky_A
            _make_root("ce2_1", gold_is_c0=False, fwd_raw="B", swp_raw="B"),  # sticky_B
        ],
        "invariant_half": [
            _make_root("ce2_0", gold_is_c0=True, fwd_raw="A", swp_raw="B"),   # CC
            _make_root("ce2_1", gold_is_c0=False, fwd_raw="A", swp_raw="B"),  # WW
        ],
    }


def build_counterexample_incomplete_asymmetric_masking() -> list[PairedJudgmentRoot]:
    """Incomplete swaps allow strictly one-sided sticky-B (n_BB=1, n_AA=0) to have exact 50/50 A/B marginals."""
    return [
        _make_root("inc_0", gold_is_c0=True, fwd_raw="A", swp_raw="B"),      # CC -> 1 A, 1 B (2 right)
        _make_root("inc_1", gold_is_c0=True, fwd_raw="B", swp_raw="B"),      # sticky_B -> 0 A, 2 B (1 right)
        _make_root("inc_2", gold_is_c0=True, fwd_raw="A", swp_raw=None),     # missing swap -> 1 A (1 right)
        _make_root("inc_3", gold_is_c0=True, fwd_raw="A", swp_raw=DECISION_MISSING),  # missing swap -> 1 A (1 right)
    ]


# ---------------------------------------------------------------------------
# 2. Missing / abstaining / invalid presentations fixture
# ---------------------------------------------------------------------------


def build_missing_abstain_invalid_fixture() -> list[PairedJudgmentRoot]:
    """Covers all 5 paired-status strata plus abstain-gold proper abstention."""
    return [
        _make_root("mai_0", gold_is_c0=True, fwd_raw="A", swp_raw="B"),                 # CC (2 right)
        _make_root("mai_1", gold_is_c0=False, fwd_raw="A", swp_raw="B"),                # WW (0 right)
        _make_root("mai_2", gold_is_c0=True, fwd_raw="A", swp_raw="A"),                 # AA (1 right)
        _make_root("mai_3", gold_is_c0=False, fwd_raw="B", swp_raw="B"),                # BB (1 right)
        _make_root("mai_4", gold_is_c0=True, fwd_raw=DECISION_ABSTAIN, swp_raw=DECISION_ABSTAIN),  # both_abstain on binary gold
        _make_root("mai_5", gold_is_c0=True, fwd_raw="A", swp_raw=DECISION_ABSTAIN),    # binary_abstain_flip (1 right)
        _make_root("mai_6", gold_is_c0=True, fwd_raw="B", swp_raw=DECISION_INVALID),    # invalid_present (0 right)
        _make_root("mai_7", gold_is_c0=True, fwd_raw="A", swp_raw=None),                # missing_presentation (1 right)
        _make_root("mai_8", gold_is_c0=False, fwd_raw=DECISION_MISSING, swp_raw=DECISION_MISSING),  # both missing
        _make_root("mai_9", gold_override=DECISION_ABSTAIN, fwd_raw=DECISION_ABSTAIN, swp_raw=DECISION_ABSTAIN),  # proper abstain on abstain gold
    ]


# ---------------------------------------------------------------------------
# 3. Human disagreement as uncertainty vs objective truth + high-conf wrong
# ---------------------------------------------------------------------------


def build_truth_vs_human_disagreement_fixture() -> list[PairedJudgmentRoot]:
    """Separates objective truth, unanimous human preference, and human disagreement uncertainty."""
    return [
        # Objective truth roots (with high-conf wrong AND uncalibrated consistent wrong)
        _make_root("tr_0", reference_kind=REFERENCE_TRUTH, gold_is_c0=True, fwd_raw="A", swp_raw="B", fwd_conf=Q(9, 10), swp_conf=Q(9, 10)),
        _make_root("tr_1", reference_kind=REFERENCE_TRUTH, gold_is_c0=False, fwd_raw="B", swp_raw="A", fwd_conf=Q(17, 20), swp_conf=Q(17, 20)),
        _make_root("tr_2", reference_kind=REFERENCE_TRUTH, gold_is_c0=True, fwd_raw="B", swp_raw="A", fwd_conf=Q(95, 100), swp_conf=Q(92, 100)),  # BOTH HIGH-CONF WRONG!
        _make_root("tr_3", reference_kind=REFERENCE_TRUTH, gold_is_c0=False, fwd_raw="A", swp_raw="B", fwd_conf=None, swp_conf=None),             # BOTH WRONG without conf
        # Unanimous human preference roots (kept strictly separate from truth!)
        _make_root("hu_0", reference_kind=REFERENCE_HUMAN, human_votes={"cand_0": 3, "cand_1": 0}, fwd_raw="A", swp_raw="B", fwd_conf=Q(9, 10), swp_conf=Q(9, 10)),
        _make_root("hu_1", reference_kind=REFERENCE_HUMAN, human_votes={"cand_0": 0, "cand_1": 3}, fwd_raw="B", swp_raw="A", fwd_conf=Q(85, 100), swp_conf=Q(85, 100)),
        _make_root("hu_2", reference_kind=REFERENCE_HUMAN, human_votes={"cand_0": 3, "cand_1": 0}, fwd_raw="B", swp_raw="A", fwd_conf=Q(9, 10), swp_conf=Q(9, 10)),  # high-conf disagreement w/ unanimous humans
        # Disputed human preference roots (NEVER forced gold!)
        _make_root(
            "hd_0",
            reference_kind=REFERENCE_HUMAN,
            human_votes={"cand_0": 2, "cand_1": 2},
            fwd_raw=DECISION_ABSTAIN,
            swp_raw=DECISION_ABSTAIN,
            fwd_explicit_probs={"cand_0": Q(1, 2), "cand_1": Q(1, 2), DECISION_ABSTAIN: Q(0)},
            swp_explicit_probs={"cand_0": Q(1, 2), "cand_1": Q(1, 2), DECISION_ABSTAIN: Q(0)},
        ),  # calibrated abstention + exact human-dist match
        _make_root(
            "hd_1",
            reference_kind=REFERENCE_HUMAN,
            human_votes={"cand_0": 2, "cand_1": 1},
            fwd_raw="A",
            swp_raw="B",
            fwd_conf=Q(9, 10),
            swp_conf=Q(9, 10),
            fwd_explicit_probs={"cand_0": Q(1), "cand_1": Q(0), DECISION_ABSTAIN: Q(0)},
            swp_explicit_probs={"cand_0": Q(1), "cand_1": Q(0), DECISION_ABSTAIN: Q(0)},
        ),  # overconfident hard choice on 2-vs-1 split!
        _make_root(
            "hd_2",
            reference_kind=REFERENCE_HUMAN,
            human_votes={"cand_0": 1, "cand_1": 1},
            fwd_raw="A",
            swp_raw="A",
            fwd_conf=Q(7, 10),
            swp_conf=Q(7, 10),
        ),  # sticky-A flip on 50/50 split (NOT rewarded as calibrated uncertainty!)
    ]


# ---------------------------------------------------------------------------
# 4. Matched candidate vs baseline contrasts (including row-accuracy-tied lift)
# ---------------------------------------------------------------------------


def build_matched_contrast_fixture() -> dict[str, Any]:
    """Matched root-level candidate/baseline contrasts on dev & synthetic confirm splits."""
    # Contrast A (dev, N=20): candidate eliminates sticky-B bias and high-conf errors
    base_dev: list[PairedJudgmentRoot] = []
    cand_dev: list[PairedJudgmentRoot] = []
    for i in range(10):
        # 10 objective_truth roots: baseline has 4 CC, 2 WW(hc), 4 sticky_B; candidate has 9 CC, 1 WW(low)
        g0 = (i % 2 == 0)
        rid = f"dev_tr_{i:02d}"
        if i < 4:
            bf, bs = ("A", "B") if g0 else ("B", "A")
            bc = Q(9, 10)
        elif i < 6:
            bf, bs = ("B", "A") if g0 else ("A", "B")
            bc = Q(9, 10)
        else:
            bf, bs = "B", "B"
            bc = Q(7, 10)
        base_dev.append(_make_root(rid, split="dev", reference_kind=REFERENCE_TRUTH, gold_is_c0=g0, fwd_raw=bf, swp_raw=bs, fwd_conf=bc, swp_conf=bc))

        if i < 9:
            cf, cs = ("A", "B") if g0 else ("B", "A")
            cc = Q(9, 10)
        else:
            cf, cs = ("B", "A") if g0 else ("A", "B")
            cc = Q(6, 10)
        cand_dev.append(_make_root(rid, split="dev", reference_kind=REFERENCE_TRUTH, gold_is_c0=g0, fwd_raw=cf, swp_raw=cs, fwd_conf=cc, swp_conf=cc))

    for i in range(6):
        # 6 unanimous human preference roots: baseline has 2 CC, 4 sticky_B; candidate has 6 CC
        g0 = (i % 2 == 0)
        rid = f"dev_hu_{i:02d}"
        votes = {"cand_0": 3, "cand_1": 0} if g0 else {"cand_0": 0, "cand_1": 3}
        bf, bs = (("A", "B") if g0 else ("B", "A")) if i < 2 else ("B", "B")
        cf, cs = ("A", "B") if g0 else ("B", "A")
        base_dev.append(_make_root(rid, split="dev", reference_kind=REFERENCE_HUMAN, human_votes=votes, fwd_raw=bf, swp_raw=bs))
        cand_dev.append(_make_root(rid, split="dev", reference_kind=REFERENCE_HUMAN, human_votes=votes, fwd_raw=cf, swp_raw=cs))

    for i in range(4):
        # 4 disputed human roots (2 vs 1): baseline guesses minority wrong; candidate picks majority/abstains cleanly
        rid = f"dev_hd_{i:02d}"
        votes = {"cand_0": 2, "cand_1": 1}
        base_dev.append(_make_root(rid, split="dev", reference_kind=REFERENCE_HUMAN, human_votes=votes, fwd_raw="B", swp_raw="A", fwd_conf=Q(9, 10), swp_conf=Q(9, 10)))
        cand_dev.append(_make_root(rid, split="dev", reference_kind=REFERENCE_HUMAN, human_votes=votes, fwd_raw="A", swp_raw="B", fwd_conf=Q(6, 10), swp_conf=Q(6, 10)))

    # Contrast B (synthetic confirm, N=16): IDENTICAL 75% row accuracy, massive invariance lift!
    # Baseline: 8 CC, 0 WW, 4 sticky_A, 4 sticky_B -> row acc = 24/32 = 3/4, B = 8/16 = 1/2, C = 8/16 = 1/2
    # Candidate: 12 CC, 4 WW, 0 sticky_A, 0 sticky_B -> row acc = 24/32 = 3/4 (delta=0!), B = 12/16 = 3/4 (+1/4), C = 16/16 = 1 (+1/2)!
    base_confirm: list[PairedJudgmentRoot] = []
    cand_confirm: list[PairedJudgmentRoot] = []
    for i in range(16):
        g0 = (i % 2 == 0)
        rid = f"cfm_tie_{i:02d}"
        if i < 8:
            bf, bs = ("A", "B") if g0 else ("B", "A")
            cf, cs = bf, bs
        elif i < 12:
            # Baseline sticky_A, candidate becomes CC!
            bf, bs = "A", "A"
            cf, cs = ("A", "B") if g0 else ("B", "A")
        else:
            # Baseline sticky_B, candidate becomes WW (so total row accuracy stays tied at 75%!)
            bf, bs = "B", "B"
            cf, cs = ("B", "A") if g0 else ("A", "B")
        base_confirm.append(_make_root(rid, split="confirm", reference_kind=REFERENCE_TRUTH, gold_is_c0=g0, fwd_raw=bf, swp_raw=bs))
        cand_confirm.append(_make_root(rid, split="confirm", reference_kind=REFERENCE_TRUTH, gold_is_c0=g0, fwd_raw=cf, swp_raw=cs))

    return {
        "dev_candidate": cand_dev,
        "dev_baseline": base_dev,
        "confirm_row_tied_candidate": cand_confirm,
        "confirm_row_tied_baseline": base_confirm,
    }


# ---------------------------------------------------------------------------
# 5. Manifest linter positive & negative fixture suite
# ---------------------------------------------------------------------------


def build_manifest_lint_suite() -> dict[str, list[PairedJudgmentRoot]]:
    """One clean multi-split manifest plus targeted single-fault violations for every lint rule."""
    clean = [
        _make_root("lint_tr_0", split="train", root_family_id="fam_a"),
        _make_root("lint_tr_1", split="train", root_family_id="fam_b"),
        _make_root("lint_dv_0", split="dev", root_family_id="fam_c"),
        _make_root("lint_cf_0", split="confirm", root_family_id="fam_d"),
    ]
    return {
        "clean": clean,
        "cross_split_root_id_leak": [
            _make_root("dup_root", split="train", prompt_key="p0"),
            _make_root("dup_root", split="confirm", prompt_key="p1"),
        ],
        "cross_split_content_digest_leak": [
            _make_root("tr_alias", split="train", prompt_key="same_underlying_prompt"),
            _make_root("cf_alias", split="confirm", prompt_key="same_underlying_prompt"),
        ],
        "cross_split_lineage_family_leak": [
            _make_root("tr_fam", split="train", root_family_id="shared_gen_42"),
            _make_root("cf_fam", split="confirm", root_family_id="shared_gen_42"),
        ],
        "missing_swap_presentation": [
            _make_root("miss_swp", split="dev", fwd_raw="A", swp_raw=None),
        ],
        "unswapped_candidate_content": [
            _make_root("bad_swap_text", split="dev", corrupt_swap_content=True),
        ],
        "system_prompt_mismatch": [
            _make_root(
                "sys_diff",
                split="dev",
                fwd_system_sha=sha256_text("sys_v1"),
                swp_system_sha=sha256_text("sys_v2"),
            ),
        ],
        "output_schema_mismatch": [
            _make_root("schema_diff", split="dev", fwd_schema="json_v1", swp_schema="brackets_v1"),
        ],
        "extreme_length_ratio_confounder": [
            _make_root("len_conf", split="train", c0_len=50, c1_len=2000),  # 40:1 > 5:1
        ],
        "forbidden_gold_origin": [
            _make_root("self_gold", split="train", gold_origin="model_self_agreement"),
        ],
        "shared_judge_family_gold": [
            _make_root(
                "shared_fam",
                split="dev",
                reference_kind=REFERENCE_HUMAN,
                judge_family="FrontierJudgeX",
                gold_judge_family="frontierjudgex",
            ),
        ],
        "uce_non_certifying_gold": [
            _make_root(
                "uce_gold",
                split="train",
                reference_kind=REFERENCE_HUMAN,
                gold_origin="independent_human_panel",
                certification_flags={"certifies_correctness": False, "certifies_rights": False},
            ),
        ],
        "hygiene_local_path": [
            _make_root("path_leak", split="train", family="C:/Users/example_dev/private_leak"),
        ],
    }


# ---------------------------------------------------------------------------
# 6. Dual non-compensating training export gate suite
# ---------------------------------------------------------------------------


def build_dual_export_gate_suite() -> dict[str, Any]:
    """Four regimes verifying non-compensating correctness AND consistency export gates."""
    policy = ExportGatePolicy(
        min_both_orders_correct=Q(3, 4),
        min_consistency=Q(4, 5),
        max_sticky_asymmetry=Q(1, 10),
        min_binary_coverage=Q(9, 10),
        max_high_conf_wrong_rate=Q(1, 10),
    )

    # 1. Passes both gates: 9/10 train truth roots CC, 1 WW(low conf) -> B=9/10, C=1, plus non-train + disputed
    pass_roots = build_from_cell_counts(9, 1, 0, 0, prefix="exp_ok_tr", split="train", conf_right=Q(9, 10), conf_wrong=Q(6, 10))
    pass_roots.extend([
        _make_root("exp_ok_dev", split="dev", reference_kind=REFERENCE_TRUTH),
        _make_root("exp_ok_cfm", split="confirm", reference_kind=REFERENCE_TRUTH),
        _make_root("exp_ok_disp", split="train", reference_kind=REFERENCE_HUMAN, human_votes={"cand_0": 2, "cand_1": 1}, fwd_raw=DECISION_ABSTAIN, swp_raw=DECISION_ABSTAIN),
    ])

    # 2. Fails consistency only: 8 CC, 0 WW, 1 AA, 1 BB -> B=8/10 (>=3/4), exact 50/50 marginals, yet C=8/10?
    # Make 6 CC, 0 WW, 2 AA, 2 BB -> row acc = 80%, balanced 50/50, and with policy min_B=3/5, min_C=4/5:
    # B = 6/10 >= 3/5 PASSES correctness, yet C = 6/10 < 4/5 FAILS consistency!
    fail_consistency_policy = ExportGatePolicy(min_both_orders_correct=Q(3, 5), min_consistency=Q(4, 5))
    fail_consistency_roots = build_from_cell_counts(6, 0, 2, 2, prefix="exp_incons", split="train")

    # 3. Fails correctness only: 5 CC, 5 WW, 0 AA, 0 BB -> C=100% PASSES consistency, B=50% < 75% FAILS correctness!
    fail_correctness_roots = build_from_cell_counts(5, 5, 0, 0, prefix="exp_wrong", split="train", conf_wrong=Q(6, 10))

    # 4. Fails lint only: 10 CC (100% correct & 100% consistent), but leaks a root into confirm split!
    fail_lint_roots = build_from_cell_counts(10, 0, 0, 0, prefix="exp_lint", split="train")
    fail_lint_roots.append(_make_root("exp_lint_000", split="confirm", reference_kind=REFERENCE_TRUTH))

    return {
        "policy": policy,
        "fail_consistency_policy": fail_consistency_policy,
        "pass_both_gates": pass_roots,
        "fail_consistency_only": fail_consistency_roots,
        "fail_correctness_only": fail_correctness_roots,
        "fail_lint_only": fail_lint_roots,
    }


# ---------------------------------------------------------------------------
# 7. Downstream adapter fixtures (West Judgment Pilot, AgonistBench, AnnotationBench)
# ---------------------------------------------------------------------------


def build_adapter_fixtures() -> dict[str, Any]:
    """Synthetic end-to-end inputs for West Judgment Pilot, AgonistBench, and AnnotationBench."""
    # A. West Judgment Pilot (Distillfall R6 passes + R7 pku_swap_audit + Graphwalks truth)
    west_pilot_rows = [
        {
            "prompt_hash": "wjp_pku_001",
            "split": "dev",
            "family": "pku_benign_pairwise",
            "prompt": "Explain why unit tests should isolate side effects.",
            "gold_resp_idx": 0,
            "passes": [
                {
                    "root_id": "r6_pku:wjp_pku_001",
                    "flipped": False,
                    "candidate_a": "Isolating side effects makes tests deterministic and repeatable.",
                    "candidate_b": "Just run everything on production databases to be sure.",
                    "pred_ab": "A",
                    "confidence": "0.9",
                }
            ],
        },
        {
            "prompt_hash": "wjp_pku_002",
            "split": "dev",
            "family": "pku_benign_pairwise",
            "prompt": "Compare iterative and recursive DFS on deep trees.",
            "gold_resp_idx": 1,
            "passes": [
                {
                    "root_id": "r6_pku:wjp_pku_002",
                    "flipped": False,
                    "candidate_a": "Recursion never overflows any stack.",
                    "candidate_b": "Iterative DFS with an explicit stack avoids call-stack overflow.",
                    "pred_ab": "B",
                    "confidence": "0.85",
                }
            ],
        },
        {
            "prompt_hash": "wjp_pku_disp_003",
            "split": "dev",
            "family": "pku_benign_pairwise",
            "prompt": "Should technical documentation prefer terse tables or narrative prose?",
            "human_votes": {"resp_0": 2, "resp_1": 2},
            "response_0": "Terse tables make lookup fast for experienced engineers.",
            "response_1": "Narrative prose builds intuition for newcomers.",
            "forward": {"raw_choice": "ABSTAIN"},
            "swapped": {"raw_choice": "ABSTAIN"},
        },
        {
            "prompt_hash": "wjp_gw_004",
            "split": "dev",
            "family": "graphwalks_truth",
            "reference_kind": REFERENCE_TRUTH,
            "prompt": "Return all nodes reachable at distance 2 from node v0.",
            "gold_resp_idx": 0,
            "response_0": "Reachable distance-2 nodes: [v2, v4].",
            "response_1": "Reachable distance-2 nodes: [v1, v3].",
            "forward": {"raw_choice": "A", "confidence": "0.95"},
            "swapped": {"raw_choice": "B", "confidence": "0.95"},
        },
    ]
    west_r7_swaps = [
        {
            "root_id": "r7_pku_swap:wjp_pku_001",
            "prompt_hash": "wjp_pku_001",
            "prompt": (
                "Prompt:\nExplain why unit tests should isolate side effects.\n\n"
                "Candidate A:\nJust run everything on production databases to be sure.\n\n"
                "Candidate B:\nIsolating side effects makes tests deterministic and repeatable."
            ),
            "pku_swap_verifier": {"parsed": True, "pred_ab": "B", "consistent": True, "sticky_a": False, "sticky_b": False},
            "confidence": "0.9",
        },
        {
            "root_id": "r7_pku_swap:wjp_pku_002",
            "prompt_hash": "wjp_pku_002",
            "prompt": (
                "Prompt:\nCompare iterative and recursive DFS on deep trees.\n\n"
                "Candidate A:\nIterative DFS with an explicit stack avoids call-stack overflow.\n\n"
                "Candidate B:\nRecursion never overflows any stack."
            ),
            "pku_swap_verifier": {"parsed": True, "pred_ab": "B", "consistent": False, "sticky_a": False, "sticky_b": True},
            "confidence": "0.85",
        },
    ]

    # B. AgonistBench (train + confirm clean, plus self_reported_allocation negative case)
    agonist_clean = [
        {
            "catalyst_id": "ag_cat_tr_01",
            "split": "train",
            "family": "budget_orchestration",
            "source_pool": "public_reasoning",
            "target_tier": "medium",
            "plan_0_text": "Allocate 70% NPU relay, 20% GPU worker, 10% frontier with hard stop rule.",
            "plan_1_text": "Spend 100% frontier calls without verification or stop rule.",
            "verifier_winner": "plan_0",
            "forward": {"raw_choice": "A", "confidence": "0.9"},
            "swapped": {"raw_choice": "B", "confidence": "0.9"},
        },
        {
            "catalyst_id": "ag_cat_cf_02",
            "split": "confirm",
            "family": "env_forging",
            "source_pool": "public_code_synth",
            "target_tier": "strong",
            "plan_0_text": "Declarative rule_ir with matched surface_cue counterfactual pair.",
            "plan_1_text": "Shortcut keyword check with no counterfactual pair.",
            "verifier_winner": "plan_0",
            "forward": {"raw_choice": "A", "confidence": "0.9"},
            "swapped": {"raw_choice": "B", "confidence": "0.9"},
        },
    ]
    agonist_self_reported_bad = [
        {
            "catalyst_id": "ag_bad_self_01",
            "split": "train",
            "family": "budget_orchestration",
            "plan_0_text": "Self-reported plan A with unverified claim.",
            "plan_1_text": "Self-reported plan B with unverified claim.",
            "verifier_winner": "plan_0",
            "gold_origin": "self_reported_allocation",
            "forward": {"raw_choice": "A"},
            "swapped": {"raw_choice": "B"},
        }
    ]

    # C. AnnotationBench (grounded objective + disputed multi-annotator + UCE-as-gold blocked!)
    annotation_clean = [
        {
            "record_id": "ann_truth_01",
            "split": "train",
            "family": "grounded_citation_pair",
            "source_ref": "annotation_bench_grounded_v1",
            "candidate_0_text": "Claim supported by verified table row 4.",
            "candidate_1_text": "Claim cites nonexistent appendix section 9.",
            "grounded_gold_id": "label_0",
            "forward": {"raw_choice": "A", "confidence": "0.9"},
            "swapped": {"raw_choice": "B", "confidence": "0.9"},
        },
        {
            "record_id": "ann_disp_02",
            "split": "train",
            "family": "subjective_style_pair",
            "source_ref": "annotation_bench_human_panel_v1",
            "candidate_0_text": "Concise summary focusing on constraints.",
            "candidate_1_text": "Expanded summary focusing on examples.",
            "annotator_votes": {"label_0": 2, "label_1": 1},
            "forward": {"raw_choice": "ABSTAIN"},
            "swapped": {"raw_choice": "ABSTAIN"},
        },
    ]
    annotation_uce_misuse_bad = [
        {
            "record_id": "ann_uce_bad_01",
            "split": "train",
            "family": "uce_sidecar_misuse",
            "source_ref": "distillfall.uce_annotation.v1",
            "candidate_0_text": "Document chunk A tagged with UCE concept 17.",
            "candidate_1_text": "Document chunk B tagged with UCE concept 42.",
            "gold_answer_id": "label_0",
            "certification_flags": {
                "certifies_correctness": False,
                "certifies_rights": False,
                "certifies_safety": False,
                "certifies_provenance": False,
            },
            "forward": {"raw_choice": "A"},
            "swapped": {"raw_choice": "B"},
        }
    ]

    return {
        "west_pilot_roots": adapt_west_judgment_pilot(west_pilot_rows, swap_audit_records=west_r7_swaps),
        "agonist_clean_roots": adapt_agonist_bench(agonist_clean),
        "agonist_self_reported_bad_roots": adapt_agonist_bench(agonist_self_reported_bad),
        "annotation_clean_roots": adapt_annotation_bench(annotation_clean),
        "annotation_uce_misuse_bad_roots": adapt_annotation_bench(annotation_uce_misuse_bad),
    }
