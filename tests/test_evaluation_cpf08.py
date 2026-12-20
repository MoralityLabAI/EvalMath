"""Separate corpus, mathematics, recorded Lean evidence and replay tests."""
from fractions import Fraction as F
from itertools import combinations, permutations, product
import json
import re
import shutil
import subprocess
import sys

import pytest

from scripts.replay_cpf08 import (AXIOMS, CONTRACT, MODEL, axiom_list, parse_frontend,
                                  validate, validate_diagnostic)
from scripts.verify_evaluation_cpf08 import (CASES, OUT, check_cases, checked_lemmas, differences,
                                             load, report)
from spiral_ln.cpf08_sources import (ARCHIVE, BLOBS, CONTROLS, PRIMARY, ROOT, UG,
                                     consumer_programs, edit, head, modules, pinned,
                                     specimens)
from spiral_ln.evaluation_cpf08 import (QUERIES, analyze, audit_bank, exhaustive,
                                        finite_probes, readouts, score)


@pytest.fixture
def evidence():
    return load(OUT / "lean.json")


def test_heads_and_coverage():
    pairs = modules()
    assert tuple(pairs) == ("original", *PRIMARY, *CONTROLS)
    m, t = pairs["original"]
    assert "theorem theorem11 (ε δ : ℝ)" in head(t)
    assert len(set(pairs.values())) == 10
    for name, (model, theorem) in pairs.items():
        assert (model == m) == (name in ("original", "errors"))
        assert (head(theorem) != head(t)) == (name == "errors")
        assert not re.search(r"\b(sorry|axiom|admit|native_decide)\b", model + theorem)
        assert model.startswith("import Mathlib\n")
    assert "Theorem.exists_binaryGapReduction" in pairs["errors"][1]
    assert "validErrors" in pairs["hidden_errors"][0]
    assert "∃ labeling, 1 - ε" in pairs["soundness"][0]
    assert "∀ labeling, (countSatisfied" in pairs["all_complete"][0]
    assert "Complexity.gameBits (construct input)" in pairs["alphabet"][0]
    assert "computation :" not in pairs["construction"][0]
    assert "finiteAlphabet :" not in pairs["construction"][0]
    assert "IsTranslationInstance" not in pairs["relations"][0]
    assert "relation.toList.flatMap" in pairs["relations"][0]
    assert "constraint.permutation" not in pairs["relations"][0]


@pytest.mark.parametrize("name", BLOBS)
def test_pins_fail_closed(tmp_path, name):
    shutil.copytree(ARCHIVE, tmp_path / "archive")
    target = tmp_path / "archive" / name
    target.write_bytes(target.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="wrong upstream blob"):
        pinned(target.parent)


def test_review_patches_are_exact(tmp_path):
    base = tmp_path / "lean" / UG
    base.mkdir(parents=True)
    cases = modules()
    changes = dict(differences())
    assert set(changes) == set(cases) - {"original"}
    for case, patch in changes.items():
        for name, content in zip(("Model.lean", "Theorem.lean"), cases["original"]):
            (base / name).write_bytes(content.encode())
        subprocess.run(["git", "-c", "core.autocrlf=false", "apply", "--whitespace=error", "-"],
                       cwd=tmp_path, input=patch.encode(), check=True)
        assert tuple((base / name).read_bytes().decode() for name in ("Model.lean", "Theorem.lean")) == cases[case]
    for bad in ("", "xx"):
        with pytest.raises(ValueError):
            edit(bad, "x", "other")


def test_cell_formula_and_false_acceptance_exhaustive():
    # All two-cell histograms up to three units per side, including empty cells and ties.
    for a, b, c, d in product(range(4), repeat=4):
        if not a + b + c + d:
            continue
        obs = {"a": 0, "b": 1}
        w = {"a": (a, b), "b": (c, d)}
        result = score(obs, w)
        assert result["ceiling"] == exhaustive(obs, w)
        risks = [x*b + y*d for x, y in product((0, 1), repeat=2) if x*a + y*c == a+c]
        assert result["min_false_accept_given_negative_at_full_recall"] == (
            str(F(min(risks), b+d)) if b+d else None)
    assert score({"a": 0}, {"a": (F(1, 3), F(1, 7))})["ceiling"] == "7/10"


@pytest.mark.parametrize("bad", [(-1, 3), (0, 0), (True, 1), (0.1, 1)])
def test_bad_prior(bad):
    with pytest.raises(ValueError):
        score({"a": 1}, {"a": bad})
    with pytest.raises(ValueError):
        score({"a": 1}, {})


def test_exact_panel(evidence):
    axioms = validate(evidence)
    actual = analyze(axioms)
    expected = {
        "signature": ("7/12", "5/6", {"errors"}),
        "plus_record": ("11/12", "1/6", set(PRIMARY) - {"source"}),
        "plus_contract_axioms": ("11/12", "1/6", set(PRIMARY) - {"source"}),
        "plus_probes": ("1", "0", set(PRIMARY)),
        "expanded": ("1", "0", set(PRIMARY)),
        "contract_axioms_alone": ("1/2", "1", set()),
        "probes_alone": ("3/4", "1/2", {"source", "soundness", "relations"}),
    }
    assert actual.keys() == expected.keys()
    for k, (opt, risk, visible) in expected.items():
        row = actual[k]
        assert row["ceiling"] == opt
        assert row["min_false_accept_given_negative_at_full_recall"] == risk
        assert row["pair"] == {n: "1" if n in visible else "1/2" for n in PRIMARY}
        assert sum(F(x) for c in row["cells"] for x in c) == 1
    alternate = analyze(axioms, tuple("hidden_errors" if x == "errors" else x for x in PRIMARY))
    assert alternate["signature"]["cells"] == [["1/2", "1/2"]]
    assert alternate["plus_record"]["ceiling"] == "11/12"
    assert actual == analyze(axioms, tuple(reversed(PRIMARY)))
    with pytest.raises(ValueError):
        analyze(axioms, ("source", "source"))


def test_fixed_and_adaptive_against_independent_partition_search():
    bank = audit_bank()
    assert bank["minimum"] == 5
    assert bank["curve"][5]["optimal"] == [["head", "source", "machine", "gap", "target"]]
    views = {name: readouts(*modules()[name]) for name in ("original", *PRIMARY)}
    w = {n: ((6, 0) if n == "original" else (0, 1)) for n in views}
    for r, expected in zip(bank["curve"], ("1/2", "2/3", "3/4", "5/6", "11/12", "1", "1"), strict=True):
        vals = {}
        for mask in combinations(QUERIES, r["budget"]):
            obs = {name: tuple(v[q] for q in mask) for name, v in views.items()}
            vals[mask] = F(exhaustive(obs, w))
        assert str(max(vals.values())) == r["adaptive_ceiling"] == r["ceiling"] == expected
        assert [list(k) for k, v in vals.items() if v == max(vals.values())] == r["optimal"]


def test_probes_and_witnesses():
    rows = {k: readouts(*v) for k, v in modules().items()}
    obs = {k: finite_probes(v) for k, v in rows.items() if k != "unapplied"}
    assert obs["original"] == (False, True, False, False)
    for i, name in enumerate(("source", "all_complete", "soundness", "relations")):
        assert [j for j in range(4) if obs[name][j] != obs["original"][j]] == [i]
    for field in ("gap", "source", "target"):
        with pytest.raises(ValueError):
            finite_probes({**rows["original"], field: ""})
    scores = [int(a == b) for a, b in product(range(2), repeat=2)]
    assert scores == [1, 0, 0, 1]
    # Distinct endpoints imply exactly 1/q average on every permutation edge.
    for q in (2, 3, 4):
        for perm in permutations(range(q)):
            assert sum(perm[a] == b for a, b in product(range(q), repeat=2)) == q
            assert all(sum(perm[a] == b for b in range(q)) == 1 for a in range(q))
    # A nonempty frustrated square. Upper bound is strict for the YES threshold below 1/4.
    counts = [sum((a == b, c == b, c == d, a != d)) for a, b, c, d in product(range(2), repeat=4)]
    assert max(counts) == 3
    assert {1 << ((n + 2).bit_length() - 1) for n in range(31)} == {2, 4, 8, 16, 32}


def test_variable_alphabet_lift():
    # Extend every binary shift assignment on a square by one zero bit.
    edges = [(0, 1), (2, 1), (2, 3), (0, 3)]

    def satisfied(labels, shifts):
        return {i for i, (x, y) in enumerate(edges) if labels[x] ^ shifts[i] == labels[y]}

    for shifts in product(range(2), repeat=4):
        lifted = tuple(shift << 1 for shift in shifts)
        for labels in product(range(4), repeat=4):
            high = tuple(label >> 1 for label in labels)
            zero = tuple(label << 1 for label in high)
            assert satisfied(labels, lifted) <= satisfied(high, shifts) == satisfied(zero, lifted)


def test_lean_evidence_and_consumer_slices(evidence):
    validate(evidence)
    check_cases(load(CASES), evidence)
    assert len(specimens()) == 19
    assert len(consumer_programs()) == 14
    raw = pinned()["MachineBinaryInputReductionLemmas.lean"]
    for name, text in consumer_programs().items():
        case = name.split("_", 1)[1][:-5]
        assert text.startswith(modules()[case][0])
        if name.startswith(("coordinates_", "malformed_", "translation_")):
            proof = text.split("variable {ε δ : ℝ} (reduction : BinaryGapReduction ε δ)\n\n")[1]
            assert proof.split("\nend BinaryGapReduction")[0].strip() in raw
    clients = consumer_programs()
    assert clients["request_original.lean"].split("example : ")[1] == (
        clients["request_errors.lean"].split("example : ")[1])
    for row in load(CASES)["cases"]:
        assert row["consumer"].endswith("_" + row["id"] + ".lean")
    assert sum(run["object"] for run in evidence["direct"].values()) == 8
    assert all(v["exit"] == 1 for v in evidence["theorem"].values())
    assert all(axiom_list(evidence["frontend"][f"query_{n}.lean"]["log"], CONTRACT) == AXIOMS
               for n in evidence["direct"] if n != "unapplied")
    assert set(load(CASES)["controls"]) == set(CONTROLS)


@pytest.mark.parametrize("path,value", [
    (("version",), "Lean 4.35.0"),
    (("pin",), "main"),
    (("frontend_exits",), [1, 0]),
    (("direct", "source", "sha256"), "rewritten"),
    (("direct", "alphabet", "object"), False),
    (("direct", "unapplied", "exit"), 137),
    (("direct", "unapplied", "log"), MODEL + ":1:0: error: unknown module"),
    (("frontend", "malformed_source.lean", "log"), "panic: failed"),
    (("frontend", "conditional_errors.lean", "log"), "warning: declaration uses sorry"),
    (("frontend", "query_source.lean", "log"), "'bogus' depends on axioms: [sorryAx]"),
    (("theorem", "errors", "exit"), 0),
])
def test_corrupt_evidence(evidence, path, value):
    where = evidence
    for k in path[:-1]:
        where = where[k]
    where[path[-1]] = value
    with pytest.raises(ValueError):
        validate(evidence)


def test_reject_missing_mixed_and_unrelated_errors(evidence):
    for log in ("", "BEGIN x", "BEGIN x\nEND x ok\nBEGIN x\nEND x ok", "panic\nBEGIN x\nEND x ok"):
        with pytest.raises(ValueError):
            parse_frontend(log, {"x": "input"})
    for bad in ("unknown module", "Tactic failed to synthesize instance", "Type mismatch"):
        log = evidence["direct"]["unapplied"]["log"] + f"\n{MODEL}:1:0: error: {bad}"
        with pytest.raises(ValueError):
            validate_diagnostic("unapplied", True, log, MODEL)
    bad = load(CASES)
    bad["cases"][0]["verification"] = "conditional_errors.lean"
    with pytest.raises(ValueError):
        check_cases(bad, evidence)


def test_preflight_and_lean_claims():
    res = subprocess.run([sys.executable, "skills/evalmath-mechinterp-power/scripts/preflight.py",
                          "--pilot", "configs/cpf08_development.json", "--report", "--strict"],
                         cwd=ROOT, capture_output=True, text=True)
    assert res.returncode == 2
    assert json.loads(res.stdout) == load(OUT / "preflight.json")
    checks = (ROOT / "lean/axioms_check.lean").read_text(encoding="utf8")
    claims = (ROOT / "lean/CLAIMS.md").read_text(encoding="utf8")
    for theorem in ("upper", "attained", "collision"):
        symbol = "FeedbackChannel.CPF08." + theorem
        assert f"#print axioms {symbol}" in checks
        assert symbol in claims and symbol in (OUT / "axioms.txt").read_text(encoding="utf8")


def test_lemma_report_is_exact():
    text = (OUT / "axioms.txt").read_text(encoding="utf8")
    assert checked_lemmas(text)["collision"] == []
    for changed in (text.replace("Quot.sound", "sorryAx"), text + text, ""):
        with pytest.raises(ValueError):
            checked_lemmas(changed)


def test_receipt():
    assert report() == load(OUT.parent / "cpf_08.json")
