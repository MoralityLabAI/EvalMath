"""Regenerate CPF-08 bounds and check the archived compiler transcript offline."""
import argparse
import difflib
import json
import sys
from hashlib import sha256
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
from scripts.replay_cpf08 import CONTRACT, require, validate
from spiral_ln.cpf08_sources import (BLOBS, CONTROLS, MATHLIB, PIN, PRIMARY,
                                     UG, digest, modules, pinned)
from spiral_ln.evaluation_cpf08 import analyze, audit_bank, finite_probes, readouts

OUT = ROOT / "output/evaluation_cpf/cpf08"
CASES = ROOT / "configs/cpf08_cases.json"
SOURCES = (
    "src/spiral_ln/cpf08_sources.py", "src/spiral_ln/evaluation_cpf08.py",
    "scripts/verify_evaluation_cpf08.py", "scripts/replay_cpf08.py",
    "scripts/cpf08_frontend.lean", "lean/FeedbackChannel/CPF08.lean",
    "tests/test_evaluation_cpf08.py", "paper/cpf08_observability.md",
    "configs/cpf08_cases.json", "configs/cpf08_development.json",
    "skills/evalmath-mechinterp-power/scripts/preflight.py",
    *(f"fixtures/external/cpf08/{name}" for name in BLOBS),
    *(f"output/evaluation_cpf/cpf08/{name}" for name in
      ("first-model.txt", "axioms.txt", "lean.json", "preflight.json", "history.md")),
)
VERDICTS = ("valid_other_source", "weaker_consequence", "weaker_consequence",
            "weaker_consequence", "valid_trivial", "weaker_by_recoding")
CONSUMERS = ("malformed_source", "request_errors", "coordinates_alphabet",
             "machine_construction", "malformed_soundness", "translation_relations")


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def check_cases(corpus, evidence):
    require(corpus["schema"] == "CPF-08/cases-1" and corpus["source"] == f"openai/math@{PIN}",
            "case provenance")
    require(bool(corpus["contract"].strip()), "missing contract")
    require([r["id"] for r in corpus["cases"]] == list(PRIMARY), "case inventory")
    require(corpus["controls"] == dict(zip(CONTROLS, ("weaker_consequence",
            "false_but_well_formed", "ill_formed"))), "negative controls")
    for row, verdict, probe in zip(corpus["cases"], VERDICTS, CONSUMERS, strict=True):
        name = row["id"]
        expected = ("conditional_errors" if name == "errors" else name) + ".lean"
        require(set(row) == {"id", "mutation", "verdict", "witness", "negative", "verification",
                             "consumer"} and all(isinstance(v, str) and v.strip() for v in row.values()),
                f"case fields: {name}")
        require(row["verdict"] == verdict and row["verification"] == expected
                and row["consumer"] == probe + ".lean", f"case binding: {name}")
        require(evidence["frontend"][expected]["status"] == "ok"
                and evidence["frontend"][row["consumer"]]["status"] == "error", name)


def provenance():
    paths = {}
    for name, blob in BLOBS.items():
        if name == "MachineBinaryInputReductionLemmas.lean":
            path = UG + "Machines/" + name
        else:
            path = UG + name if name.endswith(".lean") and name != "lakefile.lean" else name
        paths["lean/" + path] = blob
    return {"repository": "https://github.com/openai/math", "commit": PIN,
            "git_blobs": paths, "mathlib": MATHLIB,
            "paper_directory": "preprints/The-Unique-Games-Theorem-September-23-2026/build/sections/",
            "paper_blobs_read_not_vendored": {
                "00-introduction.tex": "da53e7ca7263cebd6ed268b786e8b08ef71ffa16",
                "01-preliminaries.tex": "cf08fa0cf536c8f71519acd6840ce2464cae9a2f",
                "06-finish.tex": "468dc7eacc1e769c34d9ddf2c117170d59b8e8a0"}}


def differences():
    """One reviewable unified diff per specimen, relative to the upstream repo root."""
    pairs = modules()
    for key, pair in pairs.items():
        if key == "original":
            continue
        diffs = []
        for name, before, after in zip(("Model.lean", "Theorem.lean"), pairs["original"], pair):
            path = "lean/" + UG + name
            if before != after:
                diffs.append("".join(difflib.unified_diff(
                    before.splitlines(True), after.splitlines(True), "a/" + path, "b/" + path)))
        require(len(diffs) == 1, key)
        yield key, diffs[0]


def checked_lemmas(text):
    """Check exact declarations and axiom sets in the three local printouts."""
    expected = {
        "upper": ["propext", "Classical.choice", "Quot.sound"],
        "attained": ["propext", "Quot.sound"],
        "collision": [],
    }
    lines = []
    for lemma, names in expected.items():
        suffix = ("depends on axioms: [" + ", ".join(names) + "]"
                  if names else "does not depend on any axioms")
        lines.append(f"'FeedbackChannel.CPF08.{lemma}' {suffix}")
    require(text.splitlines() == lines, "unexpected local axiom report")
    return expected


def report():
    src = pinned()
    require(src["lean-toolchain"].strip() == "leanprover/lean4:v4.34.1", "wrong toolchain")
    packages = json.loads(src["lake-manifest.json"])["packages"]
    require([p["rev"] for p in packages if p["name"] == "mathlib"] == [MATHLIB], "mathlib")
    local = checked_lemmas((OUT / "axioms.txt").read_text(encoding="utf8"))
    evidence = load(OUT / "lean.json")
    axioms = validate(evidence)
    check_cases(load(CASES), evidence)
    constructors = {k: " ".join(evidence["frontend"][f"query_{k}.lean"]["log"].split(
        CONTRACT + ".mk", 1)[1].split()) for k in axioms}
    records = {k: readouts(*modules()[k])["record"] for k in axioms}
    require(all((records[a] == records[b]) == (constructors[a] == constructors[b])
                for a in records for b in records), "constructor partition mismatch")
    panel = analyze(axioms)
    hidden = tuple("hidden_errors" if n == "errors" else n for n in PRIMARY)
    alternate = analyze(axioms, hidden)
    bank = audit_bank()
    require(panel["signature"]["ceiling"] == "7/12" and panel["plus_record"]["ceiling"] == "11/12"
            and panel["plus_probes"]["ceiling"] == "1" and alternate["signature"]["ceiling"] == "1/2",
            "source observation changed")
    require(bank["minimum"] == 5, "audit bank changed")
    require(load(ROOT / "configs/cpf08_development.json")["pilot"][0]["paired_effect"] ==
            str(F(panel["plus_record"]["ceiling"]) - F(panel["signature"]["ceiling"])), "pilot contrast")
    require(load(OUT / "preflight.json")["statistical_gate"] == "BLOCKED", "empirical scope drift")
    return {
        "schema": "CPF-08.1", "provenance": provenance(),
        "scope": "Exact finite statement fidelity. Offline receipt validates archived Lean outcomes only.",
        "checks": {"source_pins": True, "case_bindings": True, "compiler_transcript_consistent": True,
                   "constructor_partition_agreement": True,
                   "exhaustive_classifier_agreement": True, "adaptive_vs_fixed": True,
                   "negative_controls_preserved": True, "decision_lemma_axioms": True},
        "verification": {
            "version": evidence["version"],
            "direct_models": {k: v["exit"] for k, v in evidence["direct"].items()},
            "frontend": {k: v["status"] for k, v in evidence["frontend"].items()},
            "endpoint": evidence["theorem"],
            "unconditional_proof_replay": "blocked_at_import",
            "unconditional_axioms": "never_run",
            "contract_axioms": axioms, "decision_lemma_axioms": local,
            "constructor_sha256": {k: digest(v) for k, v in constructors.items()},
        },
        "weights": {"original": "1/2", "each_primary_mutant": "1/12"},
        "primary": panel, "hidden_instead_of_visible": alternate,
        "unit_cost_queries": bank,
        "probe_outputs": {n: list(finite_probes(readouts(*pair)))
                          for n, pair in modules().items() if n != "unapplied"},
        "patch_sha256": {name: digest(diff) for name, diff in differences()},
        "source_sha256": {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in SOURCES},
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path)
    cli.add_argument("--patches", type=Path, help="new directory for the nine independent patches")
    args = cli.parse_args()
    data = json.dumps(report(), sort_keys=True, indent=2) + "\n"
    if args.patches:
        args.patches.mkdir(parents=True, exist_ok=False)
        for key, diff in differences():
            (args.patches / f"{key}.patch").write_bytes(diff.encode())
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(data.encode())
    else:
        print(data, end="")
