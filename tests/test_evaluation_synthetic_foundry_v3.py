"""Exact-mathematics, protocol-flip, and Agonist referee tests for ESF-01 v3."""
from random import Random

import pytest

from spiral_ln.evaluation_synthetic_foundry import PROFILES, score_pack, write_pack
from spiral_ln.evaluation_synthetic_foundry_v3 import (
    V3_FAMILIES,
    adjudicate_match,
    generate_protocol_flip_twins,
    generate_v3,
    make_case_v3,
    run_agonist_foundry_demo,
    score_paired_twins,
    solve_v3,
    task_v3,
)


@pytest.mark.parametrize("family", V3_FAMILIES)
@pytest.mark.parametrize("profile", PROFILES)
def test_v3_families_dual_verified(family, profile):
    rng = Random(20261129)
    for _ in range(6):
        x = make_case_v3(family, rng, profile)
        pub, gold = task_v3(family, x, profile)
        assert pub["task_id"] == gold["task_id"]
        assert "answer" not in pub
        assert set(pub["requested_fields"]) == set(gold["answer"])
        assert gold["answer"] == solve_v3(family, x)


def test_v3_analytic_witnesses():
    # 1. Majority-of-3 uniform bits at k=2: terminal partition regret = 0, online automaton regret = 1/8!
    r_maj = solve_v3(
        "online_revocation",
        {
            "horizon": 3, "predicate": "majority", "revocation_rule": "none",
            "history_weights": [1] * 8, "context_weights": [1], "state_budget": 2,
        },
    )
    assert r_maj["terminal_partition_regret"] == "0"
    assert r_maj["online_automaton_regret"] == "1/8"
    assert r_maj["automaton_minus_partition_gap"] == "1/8"
    assert r_maj["max_nerode_width"] == 3
    assert r_maj["online_strictly_harder"] is True

    # 2. OR of 3 bits: Nerode width jumps 2 (none) -> 3 (anonymous) -> 5 (named_index)
    for rule, exp_w in (("none", 2), ("anonymous_drop_one", 3), ("named_index", 5)):
        cw = [1, 1, 1] if rule == "named_index" else ([1, 1] if rule == "anonymous_drop_one" else [1])
        r_or = solve_v3(
            "online_revocation",
            {
                "horizon": 3, "predicate": "or", "revocation_rule": rule,
                "history_weights": [1] * 8, "context_weights": cw, "state_budget": 2,
            },
        )
        assert r_or["nerode_widths_by_depth"][-1] == exp_w

    # 3. Hide x Feedback non-commutation
    game = {
        "num_states": 3, "num_actions": 2, "prior_weights": [1, 1, 1],
        "payoffs": [[10, 0], [0, 10], [10, 0]], "hide_map": [0, 0, 1],
    }
    r_nofb = solve_v3("operator_commutation", {**game, "feedback_enabled": False})
    r_fb = solve_v3("operator_commutation", {**game, "feedback_enabled": True})
    assert r_nofb["commutes"] is True and r_nofb["commutation_defect"] == "0"
    assert r_fb["commutes"] is False and r_fb["commutation_defect"] == "10/3"

    # 4. BPD loop: max refill trap vs XOR parity sign reversal
    r_max = solve_v3("bpd_loop", {"op": "max", "passes": 2, "component_inputs": [5, 2]})
    assert r_max["final_only_effects"] == [0, 0]
    assert r_max["all_pass_effects"] == [3, 0]
    assert r_max["monotone_inequality_holds"] is True

    r_xor = solve_v3("bpd_loop", {"op": "xor", "passes": 2, "component_inputs": [1, 1]})
    assert r_xor["clean_output"] == 0
    assert r_xor["final_only_effects"] == [1, 1]
    assert r_xor["all_pass_effects"] == [0, 0]
    assert r_xor["refill_gaps"] == [-1, -1]
    assert r_xor["parity_reversal_detected"] is True

    # 5. Self-audit gate: verify (cost=1) vs identify (depth=3) on 4-hypothesis singleton matrix
    mat = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    rv = solve_v3("self_audit_gate", {"audit_kind": "verify_vs_identify", "matrix": mat, "target_hypothesis": 0, "mode": "verify", "claimed_budget": 1})
    ri = solve_v3("self_audit_gate", {"audit_kind": "verify_vs_identify", "matrix": mat, "target_hypothesis": 0, "mode": "identify", "claimed_budget": 1})
    assert rv["verdict"] == "CLEAN" and rv["exact_certificate"] == 1
    assert ri["verdict"] == "BUDGET_UNDERSTATED" and ri["exact_certificate"] == 3


def test_protocol_flip_twins_and_cue_baseline():
    pairs_pub, pairs_gold = generate_protocol_flip_twins(count_per_flip=4, seed=20261129)
    assert len(pairs_pub) == len(pairs_gold) == 16

    # Perfect predictor gets 100% paired accuracy
    perfect = {}
    for p, g in zip(pairs_pub, pairs_gold):
        perfect[p["task_a"]["task_id"]] = g["gold_a"]["answer"]
        perfect[p["task_b"]["task_id"]] = g["gold_b"]["answer"]
    s_perf = score_paired_twins(pairs_pub, pairs_gold, perfect)
    assert s_perf["paired_accuracy"] == "1"
    assert s_perf["cue_invariant_pair_rate"] == "0"

    # Shallow cue-invariant baseline (always repeats A's answer for B) gets 50% single, 0% paired!
    shallow = {}
    for p, g in zip(pairs_pub, pairs_gold):
        shallow[p["task_a"]["task_id"]] = g["gold_a"]["answer"]
        shallow[p["task_b"]["task_id"]] = g["gold_a"]["answer"]
    s_shal = score_paired_twins(pairs_pub, pairs_gold, shallow)
    assert s_shal["single_accuracy"] == "1/2"
    assert s_shal["paired_accuracy"] == "0"
    assert s_shal["cue_invariant_pair_rate"] == "1"


def test_agonist_foundry_referee_tournament():
    tourney = run_agonist_foundry_demo()
    assert tourney["total_matches"] == 8
    assert tourney["saboteur_breaks"] == 6
    assert tourney["architect_holds"] == 2
    assert tourney["architect_invalid"] == 0
    assert tourney["llm_judge_used"] is False

    # Invalid spec fails closed
    bad = adjudicate_match({"spec_kind": "judge_rubric", "num_raters": 2}, {"attack_kind": "triad_confound_twin"})
    assert bad["outcome"] == "ARCHITECT_INVALID" and bad["architect_score"] == -1


def test_v3_split_disjointness_and_export(tmp_path):
    fams = list(V3_FAMILIES)
    dp, dg = generate_v3(fams, "baseline", 6, 303, "discovery")
    vp, vg = generate_v3(fams, "baseline", 6, 303, "development")
    assert not ({r["task_id"] for r in dp} & {r["task_id"] for r in vp})
    meta = write_pack(tmp_path / "v3_dev", vp, vg, seed=303, split="development", profile="baseline")
    assert meta["teacher_data_included"] is False
    sc = score_pack(vp, vg, [{"task_id": g["task_id"], "answer": g["answer"]} for g in vg])
    assert sc["correct"] == sc["total"] == len(vp)
