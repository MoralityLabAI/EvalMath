"""Regression and exact-mathematics tests for ESF-01 v2 new generators."""
from fractions import Fraction as F
from random import Random

import pytest

from spiral_ln.evaluation_synthetic_foundry import PROFILES, score_pack, write_pack
from spiral_ln.evaluation_synthetic_foundry_v2 import (
    NEW_FAMILIES,
    generate_v2,
    make_case_v2,
    solve_v2,
    task_v2,
)


@pytest.mark.parametrize("family", NEW_FAMILIES)
@pytest.mark.parametrize("profile", PROFILES)
def test_v2_families_dual_verified(family, profile):
    rng = Random(20261129)
    for _ in range(8):
        x = make_case_v2(family, rng, profile)
        pub, gold = task_v2(family, x, profile)
        assert pub["task_id"] == gold["task_id"]
        assert "answer" not in pub
        assert set(pub["requested_fields"]) == set(gold["answer"])
        assert gold["answer"] == solve_v2(family, x)


def test_v2_known_analytic_witnesses():
    # 1. cpf_moment: m1=1/2, m2=3/8 -> m3 in [9/32, 11/32]; beta=1/4, e=1/3 -> k2 excess = (1/4)(3/4)(2/3)^2 = 1/12
    r1 = solve_v2("cpf_moment", {"m1": "1/2", "m2": "3/8", "beta": "1/4", "e": "1/3"})
    assert r1["m3_lower"] == "9/32"
    assert r1["m3_upper"] == "11/32"
    assert r1["m3_width"] == "1/16"
    assert r1["blindspot_k2_excess"] == "1/12"

    # 2. triad_confound: Feedback E1 witness (w=1/2, e_easy=0, e_hard=1/2, pi=1/2, rho=0)
    # True error = 1/4 -> true polarity^2 = 1/4, triad apparent polarity^2 = 1/2 -> bias = 1/4, Walsh4 = 1/4
    r2 = solve_v2(
        "triad_confound",
        {"w_easy": "1/2", "e_easy": "0", "e_hard": "1/2", "pi": "1/2", "rho_copy_12": "0"},
    )
    assert r2["true_marginal_error"] == "1/4"
    assert r2["true_polarity_squared"] == "1/4"
    assert r2["triad_apparent_polarity_squared"] == "1/2"
    assert r2["triad_bias_squared_polarity"] == "1/4"
    assert r2["tetrad_tau1"] == "0"
    assert r2["tetrad_tau2"] == "0"
    assert r2["walsh_4_residual"] == "1/4"

    # 3. faw_parity: parity plateau causes myopic 1-step stopping at m=1 while global optimum is m=3
    # q=3/4: A1 = 3/4, A2 = 3/4, A3 = 27/32 = 0.84375.
    # For n=32, c=1: V(0)=0, V(1)=7, V(2)=6 (<7, myopic stops at 1!), V(3)=32*(11/32)-3=8 (>7, global opt is 3!)
    r3 = solve_v2("faw_parity", {"q": "3/4", "n": 32, "cost": "1", "cap": 5})
    assert r3["myopic_m"] == 1
    assert r3["global_optimal_m"] == 3
    assert r3["myopic_suboptimality_gap"] == "1"
    assert r3["parity_plateau_verified"] is True

    # 4. f2_cover_gap: full F_2^3 \ {0} has integer opt = 3, fractional opt = 7/4, ratio = 12/7
    all_f2_3 = [[a, b, c] for a in (0, 1) for b in (0, 1) for c in (0, 1) if a or b or c]
    r4 = solve_v2("f2_cover_gap", {"dim": 3, "cells": all_f2_3, "alternatives": all_f2_3})
    assert r4["integer_cover_opt"] == 3
    assert r4["fractional_cover_opt"] == "7/4"
    assert r4["integrality_ratio"] == "12/7"


def test_v2_split_disjointness_and_scoring(tmp_path):
    fams = list(NEW_FAMILIES)
    disc_p, disc_g = generate_v2(fams, "baseline", 8, 777, "discovery")
    dev_p, dev_g = generate_v2(fams, "baseline", 8, 777, "development")
    assert len(disc_p) == len(disc_g) == 32
    assert len(dev_p) == len(dev_g) == 32
    assert not ({r["task_id"] for r in disc_p} & {r["task_id"] for r in dev_p})
    meta = write_pack(tmp_path / "v2_dev", dev_p, dev_g, seed=777, split="development", profile="baseline")
    assert meta["teacher_data_included"] is False
    preds = [{"task_id": g["task_id"], "answer": g["answer"]} for g in dev_g]
    sc = score_pack(dev_p, dev_g, preds)
    assert sc["correct"] == sc["total"] == 32
