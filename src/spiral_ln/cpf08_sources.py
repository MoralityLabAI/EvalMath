"""CPF-08. Byte-pinned inputs and single-purpose edits of the actual Lean sources."""
from hashlib import sha1, sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / "fixtures/external/cpf08"
PIN = "7ef5c0cc5ca4b0e072b7a050fca09ab24bc6fa3a"
MATHLIB = "d13f23b723b8a846827a245b89c10fc7d3f11612"
UG = "OAI/Computability/UniqueGames/"
BLOBS = {
    "MachineBinaryInputReductionLemmas.lean": "16ae9793492b21a985e6d340bba1c8b9b3c01005",
    "Model.lean": "748ef33de28fd4154206ab82f501e72cdb7b439b",
    "Theorem.lean": "5946d0262d07a5b1e55778ab984ecf9b6d5b8a4c",
    "lean-toolchain": "ba8ebf2dbaf6a668cd2a0e086186d6d569b69ff5",
    "lake-manifest.json": "67d01d2717d0aaff59fb8814bb53581b961f42b4",
    "lakefile.lean": "cd24ca2ee09fb6fe33e82400534d9e60a616125b",
    "LICENSE": "261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64",
}
PRIMARY = ("source", "errors", "alphabet", "construction", "soundness", "relations")
CONTROLS = ("hidden_errors", "all_complete", "unapplied")
CONTRACT = "OAI.UniqueGamesTheorem.Explicit.MachineOutputContract.BinaryGapReduction"


def digest(text):
    return sha256(text.encode()).hexdigest()


def pinned(directory=ARCHIVE):
    sources = {}
    for name, pin in BLOBS.items():
        data = (directory / name).read_bytes()
        if sha1(f"blob {len(data)}\0".encode() + data).hexdigest() != pin:
            raise ValueError(f"wrong upstream blob: {name}")
        sources[name] = data.decode("utf-8")
    return sources


def edit(text, before, after):
    if text.count(before) != 1:
        raise ValueError(f"missing or ambiguous mutation anchor: {before!r}")
    return text.replace(before, after)


def between(text, left, right):
    if text.count(left) != 1 or text.count(right) != 1:
        raise ValueError("ambiguous declaration boundary")
    return text[text.index(left):text.index(right, text.index(left))]


def head(theorem):
    return theorem[theorem.index("theorem theorem11"):].split(" :=", 1)[0]


def modules():
    """Each pair is (complete Model, complete Theorem). No imported proof is patched."""
    src = pinned()
    m, t = src["Model.lean"], src["Theorem.lean"]
    out = {"original": (m, t)}
    out["source"] = (edit(m, "∃ formula, BinaryEncoding.decodeFormula input = some formula ∧ "
                          "formula.Satisfiable", "True"), t)
    endpoint = """theorem theorem11 :
    ∃ ε δ : ℝ, 0 < ε ∧ ε < 1 / 2 ∧ 0 < δ ∧ δ < 1 / 2 ∧
      Nonempty (Explicit.MachineOutputContract.BinaryGapReduction ε δ) := by
  refine ⟨(1 / 4 : ℝ), 1 / 4, by norm_num, by norm_num, by norm_num, by norm_num, ?_⟩
  exact Theorem.exists_binaryGapReduction _ _ (by norm_num) (by norm_num)
    (by norm_num) (by norm_num)

"""
    old = between(t, "theorem theorem11", "\nend UniqueGamesTheorem\n")
    out["errors"] = (m, edit(t, old, endpoint.rstrip() + "\n"))
    computation = between(m, "  computation :", "  completeness :")
    uniform = between(m, "  alphabet : Nat", "  simpleBipartite :")
    dependent = """  alphabet : List Bool → Nat
  alphabetAtLeastTwo : ∀ input, 2 ≤ alphabet input
  dimension : List Bool → Nat
  dimensionPositive : ∀ input, 1 ≤ dimension input
  coordinates : ∀ input, Fin (alphabet input) ≃ Integration.BinaryLinear.Vector (dimension input)
  construct : ∀ input, Instance (alphabet input)
"""
    variable = edit(m, uniform, dependent)
    variable = edit(variable, "IsTranslationInstance coordinates (construct input)",
                    "IsTranslationInstance (coordinates input) (construct input)")
    variable = edit(variable, "Complexity.gameBits construct",
                    "(id : List Bool → List Bool) (fun input => Complexity.gameBits (construct input))")
    out["alphabet"] = (variable, t)
    out["construction"] = (edit(m, computation, ""), t)
    out["soundness"] = (edit(m, "∀ labeling, (countSatisfied", "∃ labeling, (countSatisfied"), t)

    # Removing bijections alone would leave translation as an implicit permutation.
    # Replace both obligations and explicitly serialize all q^2 Boolean entries.
    rel = edit(m, "  permutation : PermutationTable alphabet",
               "  relation : Vector (Vector Bool alphabet) alphabet")
    rel = edit(rel, "decide (constraint.permutation.images[labeling constraint.source] = "
               "labeling constraint.target)", "constraint.relation[labeling constraint.source]"
               "[labeling constraint.target]")
    rel = edit(rel, between(m, "namespace UniqueGamesTheorem.Integration.TranslationTarget",
                            "namespace UniqueGamesTheorem.Foundations.Complexity\n\ndef encodeWord"), "")
    rel = edit(rel, between(m, "  translations :", "  computation :"), "")
    rel = edit(rel, "tableWords constraint.permutation",
               "\n    constraint.relation.toList.flatMap (fun row => row.toList.map Bool.toNat)")
    rel = edit(rel, "constraint.target.val] ++ \n", "constraint.target.val] ++\n")
    out["relations"] = (rel, t)
    # Same existential error pair hidden behind the original endpoint type.
    out["hidden_errors"] = (edit(m, "structure BinaryGapReduction (ε δ : ℝ) where",
        """structure BinaryGapReduction (_requestedε _requestedδ : ℝ) where
  ε : ℝ
  δ : ℝ
  validErrors : 0 < ε ∧ ε < 1 / 2 ∧ 0 < δ ∧ δ < 1 / 2"""), t)
    out["all_complete"] = (edit(m, "∃ labeling, 1 - ε", "∀ labeling, 1 - ε"), t)
    out["unapplied"] = (edit(m, "  alphabet : Nat\n", "  alphabet : List Bool → Nat\n"), t)
    return out


def conditional_endpoint(theorem):
    """Use the exact helper TYPE as a local premise. No axiom, placeholder or proof stub."""
    helper = between(theorem, "theorem exists_binaryGapReduction ", " := by\n  obtain")
    typ = helper.removeprefix("theorem exists_binaryGapReduction ").replace(
        " :\n    Nonempty", ",\n    Nonempty")
    body = between(theorem, "theorem theorem11", "\nend UniqueGamesTheorem\n")
    body = edit(body, "Theorem.exists_binaryGapReduction", "helper")
    return ("\nnamespace OAI.UniqueGamesTheorem\n"
            f"variable (helper : ∀ {typ})\ninclude helper in\n{body}"
            "#print axioms theorem11\nend OAI.UniqueGamesTheorem\n")


def specimens():
    """Unaltered and mutated files, plus separate conditional proofs and queries."""
    pairs = modules()
    result = {f"{name}.lean": m for name, (m, _) in pairs.items() if name != "errors"}
    for name in ("original", "errors"):
        m, t = pairs[name]
        result[f"conditional_{name}.lean"] = m + conditional_endpoint(t)
    for name, (model, _) in pairs.items():
        if name not in ("unapplied", "errors"):
            result[f"query_{name}.lean"] = model + (
                f"\n#print axioms {CONTRACT}\n#check {CONTRACT}.mk\n")
    return result


def consumer_programs():
    """Replay selected unedited downstream theorems against full edited models."""
    original = pinned()["MachineBinaryInputReductionLemmas.lean"]
    prologue = ("\nnamespace OAI\n" +
                between(original, "namespace UniqueGamesTheorem.Explicit.MachineOutputContract",
                        "/-! A canonical orientation") +
                between(original, "namespace BinaryGapReduction", "theorem nonempty (input"))
    epilogue = "\nend BinaryGapReduction\nend UniqueGamesTheorem.Explicit.MachineOutputContract\nend OAI\n"
    # The first three proofs are byte slices of the pinned consumer. The final two
    # projections are CPF-08 probes of fields whose consumers have more imports.
    probes = {
        "malformed": between(original, "theorem malformed_soundness", "end BinaryGapReduction"),
        "coordinates": between(original, "theorem alphabet_eq_two_pow", "theorem no_loops (input"),
        "translation": between(original, "theorem translation_equation", "/-- The machine's exact output"),
        "machine": """theorem fixed_machine :
    Complexity.MachineFiniteAlphabet.FiniteAlphabet reduction.computation.tm :=
  reduction.finiteAlphabet
""",
        "complete": """theorem yes_label (input : List Bool) (yes : BinaryLanguage.language input) :
    ∃ labeling, 1 - ε ≤ (countSatisfied labeling (reduction.construct input).constraints : ℝ) /
      (reduction.construct input).constraints.length :=
  reduction.completeness input yes
""",
    }
    match = {"malformed": ["source", "soundness", "hidden_errors"],
             "coordinates": ["alphabet"], "translation": ["relations"],
             "machine": ["construction"], "complete": ["all_complete"]}
    pairs = modules()
    programs = {f"{probe}_{name}.lean": pairs[name][0] + prologue + probes[probe] + epilogue
                for probe, names in match.items() for name in ["original", *names]}

    # Keep the client unchanged. Demand the entire family of reductions at the
    # interface, with no extra use of the local hypothesis to repair the client.
    for name in ("original", "errors"):
        m, t = pairs[name]
        endpoint = conditional_endpoint(t)
        requested = between(endpoint, "variable (helper : ", ")\ninclude helper in").removeprefix(
            "variable (helper : ")
        programs[f"request_{name}.lean"] = m + edit(endpoint, "#print axioms theorem11",
            f"include helper in\nexample : {requested} :=\n  theorem11 helper")
    return programs
