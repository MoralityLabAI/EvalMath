"""Offline CPF-08 replay. Use a Lean 4.34.1 binary and a prebuilt LEAN_PATH.

Each Model.lean runs in its own module tree. Only the two Theorem.lean runs
may use a prebuilt, unmodified OAI proof closure. No Lake commands or installs.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from spiral_ln.cpf08_sources import (CONTRACT, MATHLIB, PIN, UG, consumer_programs,
                                     digest, modules, specimens)

DRIVER = ROOT / "scripts/cpf08_frontend.lean"
COMPILER = "5045d0056413266e57c625dcd7c365b10e377c52"
MODEL = UG + "Model.lean"
ENDPOINT = "OAI.UniqueGamesTheorem.theorem11"
AXIOMS = ["Classical.choice", "Quot.sound", "propext"]
NEGATIVE = {
    "unapplied": ("Application type mismatch", "Application type mismatch"),
    "coordinates_alphabet": ("failed to synthesize instance", "Unknown identifier", "unsolved goals"),
    "malformed_soundness": ("Tactic ",),
    "malformed_hidden_errors": ("Tactic ",),
    "malformed_source": ("Unknown identifier",),
    "translation_relations": ("Invalid field", "failed to prove index", "Invalid field"),
    "machine_construction": ("Invalid field", "Unknown identifier"),
    "complete_all_complete": ("Type mismatch",),
    "request_errors": ("Type mismatch",),
}
DETAIL = {
    "unapplied": ("List Bool → ℕ", "Fin alphabet", "Instance alphabet"),
    "coordinates_alphabet": ("HPow (List Bool → ℕ)", "reduction.coordinates"),
    "malformed_soundness": ("could not unify", "reduction.soundness input", "∃ labeling", "∀ (labeling"),
    "malformed_hidden_errors": ("could not unify", "reduction.δ", "reduction.soundness input"),
    "malformed_source": ("decoded",),
    "translation_relations": ("Constraint.permutation", "BinaryGapReduction.translations"),
    "machine_construction": ("BinaryGapReduction.computation", "reduction.finiteAlphabet"),
    "complete_all_complete": ("reduction.completeness input yes", "∃ labeling", "∀ (labeling"),
    "request_errors": ("theorem11 helper", "∃ ε δ", "∀ (ε δ : ℝ)"),
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def parse_frontend(log, files):
    items = {}
    active = None
    lines = []
    for line in log.splitlines():
        if line.startswith("BEGIN "):
            name = line[6:]
            require(active is None and name in files and name not in items, line)
            active = name
        elif line.startswith("END "):
            require(active and line in (f"END {active} ok", f"END {active} error"), line)
            items[active] = {"status": line.split()[-1], "sha256": digest(files[active]),
                             "log": "\n".join(lines).strip()}
            active = None
            lines = []
        elif active:
            lines.append(line)
        else:
            require(not line.strip(), f"unscoped diagnostics: {line}")
    require(active is None and set(items) == set(files), "incomplete frontend transcript")
    return items


def validate_diagnostic(name, failed, log, file):
    """A process crash, import failure or unrelated Lean error is never a predicted rejection."""
    require("declaration uses" not in log and "sorryAx" not in log, name)
    require(not re.search(r"(?im)^(?:panic|uncaught exception|fatal|exception|internal error)", log),
            f"tool failure for {name}")
    errors = re.findall(r"(?m)^(.+?):\d+:\d+: error(?:\([^)]+\))?: (.*)$", log)
    require(failed == (name in NEGATIVE), f"unexpected outcome for {name}")
    require(all(f == file for f, _ in errors), f"wrong file for {name}")
    require(len(errors) == len(NEGATIVE.get(name, ())), f"unexpected diagnostic count for {name}")
    require(len(re.findall(r"(?m)(?:^|: )error(?:\([^)]+\))?:", log)) == len(errors),
            f"unlocated error for {name}")
    if failed:
        for (_, line), prefix in zip(errors, NEGATIVE[name]):
            require(line.startswith(prefix), f"{name}: {line}")
        require(all(part in log for part in DETAIL[name]), f"unrelated failure for {name}")
    else:
        require("sorry" not in log, f"admission in {name}")


def axiom_list(log, declaration):
    matches = re.findall(r"'([^']+)' depends on axioms: \[([^\]]*)\]", log)
    require(len(matches) == 1 and matches[0][0] == declaration, f"missing report: {declaration}")
    names = sorted(a.strip() for a in matches[0][1].split(","))
    require(names == AXIOMS, f"{declaration}: {names}")
    return names


def validate(evidence):
    """Validate materialized inputs and captured outcomes without invoking Lean."""
    require(evidence["schema"] == "CPF-08/lean-1", "evidence schema")
    require(evidence["pin"] == PIN and evidence["mathlib"] == MATHLIB, "pin drift")
    require("version 4.34.1," in evidence["version"] and COMPILER in evidence["version"], "compiler")
    require(evidence["driver"] == digest(DRIVER.read_text(encoding="utf8")), "driver drift")
    files = {**specimens(), **consumer_programs()}
    runs = evidence["frontend"]
    require(runs.keys() == files.keys() and evidence["frontend_exits"] == [0, 0], "frontend inventory")
    axioms = {}
    for filename, text in files.items():
        name, run = filename[:-5], runs[filename]
        require(digest(text) == run["sha256"] and run["status"] in ("ok", "error"), filename)
        require(not re.search(r"\b(sorry|admit|axiom|native_decide)\b", text), "admitted source")
        validate_diagnostic(name, run["status"] == "error", run["log"], filename)
        if name.startswith("query_"):
            axioms[name[6:]] = axiom_list(run["log"], CONTRACT)
            require(CONTRACT + ".mk" in run["log"], "missing constructor")
        if name.startswith("conditional_"):
            axiom_list(run["log"], ENDPOINT)
    pairs = modules()
    direct = evidence["direct"]
    require(set(direct) == set(pairs) - {"errors"}, "direct inventory")
    for name, run in direct.items():
        require(run["sha256"] == digest(pairs[name][0]), f"direct input: {name}")
        require(type(run["exit"]) is int and run["exit"] in (0, 1), "compiler crash")
        require(run["object"] is (run["exit"] == 0), "missing or stale object")
        validate_diagnostic(name, run["exit"] == 1, run["log"], MODEL)
        require((runs[name + ".lean"]["status"] == "ok") == run["object"], "disagreement")
    require(set(evidence["theorem"]) == {"original", "errors"}, "endpoint inventory")
    for name, run in evidence["theorem"].items():
        require(run["sha256"] == digest(pairs[name][1]), "endpoint drift")
        require(type(run["exit"]) is int and run["exit"] == 1 and run["first_line"] ==
                f"full_{name}.lean:1:0: error: unknown module prefix 'OAI'",
                "full endpoint result changed, review separately")
    return axioms


def collect(work, version):
    """Collect from a completed run, checking the actual files before attaching digests."""
    def read(p):
        return p.read_text(encoding="utf8")

    def check(p, expected):
        require(p.read_bytes() == expected.encode(), f"file differs: {p.name}")
        return digest(expected)

    frontend = {}
    for folder, log, files in [("inputs", "panel", specimens()),
                               ("consumers", "consumers", consumer_programs())]:
        for name, text in files.items():
            check(work / folder / name, text)
        frontend.update(parse_frontend(read(work / f"{log}.log"), files))
    direct, theorem = {}, {}
    for line in read(work / "direct/exit.txt").splitlines():
        name, code = line.split()
        require(name not in direct and name in modules(), "bad direct case")
        folder = work / "direct" / name
        direct[name] = {"exit": int(code), "log": read(folder / "lean.log").strip(),
                        "sha256": check(folder / MODEL, modules()[name][0]),
                        "object": (folder / MODEL).with_suffix(".olean").is_file()}
    for name in ("original", "errors"):
        lines = read(work / f"{name}-theorem.log").splitlines()
        theorem[name] = {
            "sha256": check(work / f"inputs/full_{name}.lean", modules()[name][1]),
            "exit": int(read(work / f"{name}-theorem.exit")),
            "first_line": lines[0] if lines else "",
        }
    return {"schema": "CPF-08/lean-1", "pin": PIN, "version": version.strip(), "mathlib": MATHLIB,
            "driver": digest(read(DRIVER)), "direct": direct, "frontend": frontend,
            "frontend_exits": [int(read(work / f"{k}.exit")) for k in ("panel", "consumers")],
            "theorem": theorem}


def replay(lean, work):
    version = subprocess.check_output([lean, "--version"], text=True)
    require("version 4.34.1," in version and COMPILER in version, "wrong Lean")
    work.mkdir(parents=True, exist_ok=False)

    def invoke(folder, args, log):
        with log.open("wb") as stream:
            result = subprocess.run([lean, "-j2", *args], cwd=folder, stdout=stream,
                                    stderr=subprocess.STDOUT, timeout=2400)
        log.with_suffix(".exit").write_text(str(result.returncode), encoding="utf8")
        return result.returncode

    for name, (m, _) in modules().items():
        if name == "errors":
            continue
        folder = work / "direct" / name
        p = folder / MODEL
        p.parent.mkdir(parents=True)
        p.write_bytes(m.encode())
        rc = invoke(folder, ["-DautoImplicit=false", "-o", MODEL[:-5] + ".olean", MODEL],
                    folder / "lean.log")
        with (work / "direct/exit.txt").open("a", encoding="utf8") as stream:
            print(name, rc, file=stream)
    for folder, log, files in [(work / "inputs", "panel", specimens()),
                               (work / "consumers", "consumers", consumer_programs())]:
        folder.mkdir()
        for name, text in files.items():
            (folder / name).write_bytes(text.encode())
        invoke(folder, ["--run", str(DRIVER), *sorted(files)], work / f"{log}.log")
    for name in ("original", "errors"):
        file = f"full_{name}.lean"
        (work / "inputs" / file).write_bytes(modules()[name][1].encode())
        invoke(work / "inputs", ["-DautoImplicit=false", file], work / f"{name}-theorem.log")
    evidence = collect(work, version)
    (work / "evidence.json").write_bytes((json.dumps(evidence, indent=2, ensure_ascii=False,
                                                     sort_keys=True) + "\n").encode())
    # A machine with a full OAI build can move beyond the captured import failures.
    # Never report an old failure as today's outcome. Save novel logs for review.
    if any(run["exit"] == 0 for run in evidence["theorem"].values()):
        print("Endpoint advanced beyond archived failure. Review new results in", work)
        return 3
    validate(evidence)
    print("Model and consumer outcomes reproduced. Both complete theorem imports FAILED.")
    return 2


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--lean", required=True, type=Path)
    cli.add_argument("--work", required=True, type=Path, help="a new scratch directory")
    args = cli.parse_args()
    sys.exit(replay(args.lean.resolve(), args.work.resolve()))
