# CPF-08 · Which changes to a theorem can a verifier see?

**Exact finite example, one source theorem, six primary edits, three controls.**
A verifier that sees the statement of `theorem11` can achieve at most **7/12**
accuracy on the balanced panel below. Adding the reduction record raises that to
**11/12**. The remaining ambiguity is the meaning of the source language. Both
records literally refer to the same name. Even their Lean constructor printouts
agree. Testing the empty bit string separates the two cases.

The [receipt](../output/evaluation_cpf/cpf_08.json) records both the finite result
and the limits of the [compiler evidence](../output/evaluation_cpf/cpf08/lean.json).
The full theorem build failed at imports. Nothing here establishes or refutes
the upstream proof, measures a model, or estimates a population error rate.

## Contract reconstructed from the primary sources

The [manuscript introduction](https://github.com/openai/math/blob/7ef5c0cc5ca4b0e072b7a050fca09ab24bc6fa3a/preprints/The-Unique-Games-Theorem-September-23-2026/build/sections/00-introduction.tex#L11-L44)
uses the maximum satisfied fraction on a nonempty list of constraints. Its
[preliminaries](https://github.com/openai/math/blob/7ef5c0cc5ca4b0e072b7a050fca09ab24bc6fa3a/preprints/The-Unique-Games-Theorem-September-23-2026/build/sections/01-preliminaries.tex)
allow weighted intermediate games. The [final construction](https://github.com/openai/math/blob/7ef5c0cc5ca4b0e072b7a050fca09ab24bc6fa3a/preprints/The-Unique-Games-Theorem-September-23-2026/build/sections/06-finish.tex)
requires explicit unweighted games. A lower bound on the maximum needs a
witness. An upper bound must hold for every labeling.

The [implementation](../fixtures/external/cpf08/Theorem.lean#L26-L30) contains
`OAI.UniqueGamesTheorem.theorem11`. For each independently fixed real
$0 < ε, δ < 1/2$ it asserts that
`Explicit.MachineOutputContract.BinaryGapReduction ε δ` is inhabited.
The [record](../fixtures/external/cpf08/Model.lean#L203-L222) and its dependencies
supply the actual obligations.

* An input is raw bits. The decoder accepts canonical binary variable names,
  three literal slots per clause, repeated names and repeated literals. An
  input is YES exactly when it decodes without trailing bits to a satisfiable
  formula. Malformed inputs are NO. The single false bit terminates an empty,
  satisfiable formula. The empty string cannot terminate even that formula.
* One positive dimension $s$, $q=2^s$, a coordinate equivalence and the
  constructor are fixed before the input. One polynomial-time TM2 computation
  uses raw input length, emits the specified unary word serialization and has
  finite physical tape alphabets. None of these choices depends on the instance.
* Each game has a nonempty list of distinct oriented bipartite edges. Inverse
  tables certify permutations and a common coordinate system makes each edge
  a translation over $\mathbb F_2^s$. The output serializes forward tables.
  For YES some labeling satisfies at least $1-ε$ of the occurrences. For NO
  every labeling satisfies at most $δ$.

The formal binary codec and machine details are implementation commitments.
Fidelity here means retaining these specific obligations. A weaker consequence
can be mathematically correct while receiving a negative fidelity label.

## Sharp decision bound

**Algebraic identity.** Use a fixed finite distribution on inputs with binary
gold. A deterministic channel gives an observation $v$. Group the inputs by
identical observation and let $g_v,b_v$ be the unnormalized masses of faithful
and changed statements in each group. For nonzero total mass $M$,

$$
 A^* = \frac{\sum_v \max(g_v,b_v)}{M},\qquad
 \mathrm{FPR}_{\min,\,\mathrm{recall}=1}
 = \frac{\sum_{v:g_v>0} b_v}{\sum_v b_v}.
$$

Both classes have positive mass here. The second expression requires a
nonzero denominator. Accepting a cell earns $g_v$ and rejecting earns $b_v$.
Randomization gives a convex combination. Majority in each cell attains the
bound, including ties. Perfect recall forces acceptance of every cell with
positive faithful mass. Reject the rest to attain the stated minimum.
[Lean](../lean/FeedbackChannel/CPF08.lean) checks the deterministic upper bound
and attainment for natural multiplicities, and the balanced collision identity.
Clear common denominators for rational weights. The randomized and recall
arguments are on paper.

**Panel law.** Pick a primary family uniformly, then flip a fair coin for the
original or the edit. This assigns 1/2 to the sole original and 1/12 to each
changed specimen. Filenames, identifiers, compiler warnings, helper bodies and
gold are hidden. A verifier may learn the complete finite law. The scores are
attainable information bounds, including by memorization. They give no guarantee
of semantic understanding. If $d$ mutants have different observations from
the original, accuracy is $(6+d)/12$ and minimum false acceptance at perfect
recall is $(6-d)/6$. Mutants may collide with each other.

| Family | Signature | + record | + contract axioms | + probes | Expanded | Probes alone |
|---|---:|---:|---:|---:|---:|---:|
| Trivial source | 1/2 | 1/2 | 1/2 | 1 | 1 | 1 |
| Existential errors at endpoint | 1 | 1 | 1 | 1 | 1 | 1/2 |
| Input-dependent alphabet | 1/2 | 1 | 1 | 1 | 1 | 1/2 |
| Unrestricted constructor | 1/2 | 1 | 1 | 1 | 1 | 1/2 |
| Selected labeling | 1/2 | 1 | 1 | 1 | 1 | 1 |
| General relations | 1/2 | 1 | 1 | 1 | 1 | 1 |
| **Pooled accuracy** | **7/12** | **11/12** | **11/12** | **1** | **1** | **3/4** |
| **Minimum false acceptance at perfect recall** | **5/6** | **1/6** | **1/6** | **0** | **0** | **1/2** |

The first five observations accumulate. The signature is the normalized
theorem header through its conclusion, before the proof. The record is the
one-level structure declaration without unfolding referenced definitions.
The verifier also checks that equality among these records agrees with equality
of the captured Lean `#check BinaryGapReduction.mk` outputs. The next channel
adds the sorted `#print axioms` names for the **record declaration**. All eight
elaborated versions use only `propext`, `Classical.choice` and `Quot.sound`.
This observation alone has ceiling 1/2 on every pair. A dependency audit of the
unconditional proof would be a different experiment and has no measured score here.

The four finite probes return the YES status of the empty bit string, the
completeness and soundness tests on a single identity edge at quarter errors,
and whether a two-label relation can admit two outputs for label zero. They
interpret only the pinned edited clauses in Python, using all four labelings
and all 16 Boolean tables. Expanded access adds the named source and target
declarations and field slices in [the verifier](../src/spiral_ln/evaluation_cpf08.py).
The separately reconstructed contract defines the gold. No oracle supplies
the answer to a classifier. Each score is checked by enumerating all binary
decision maps on the actual observation cells.

## Why the labels differ

The [versioned cases](../configs/cpf08_cases.json) separate mutation,
semantic verdict, argument, invalid inference and evidence links. These are
mathematical arguments unless explicitly marked as compiler observations.
Weakening refers to the obligations a witness must discharge. No complexity
class separation or independence of two closed statements follows.

1. **Source.** Setting the language to True changes the problem. A constant
   identity edge on two vertices over two labels works for every error pair.
   A constant-output machine can ignore the input and emit fixed bits. The NO
   premise is impossible. The empty string refutes equality of the languages.
2. **Errors.** The visible edit asks for one admissible pair. Instantiate the
   original hypothesis at $(1/4,1/4)$. The predicate $ε≥1/4$ and $δ≥1/4$
   witnesses failure of the abstract converse at $(1/8,1/4)$. The original
   stronger helper remains in this file. Only the exported claim is scored.
   The **hidden** edit instead ignores the two requested parameters and stores
   an admissible pair inside the record. One such record can be reused at any
   requested pair. Conversely instantiate at the quarters and extract the stored
   pair. Swapping this variant into the panel drops signature accuracy to
   **1/2**. The record restores **11/12**. A second control replaces existential
   completeness with universal completeness. This type elaborates but its
   inhabitation claim is false. On a YES word a uniform random labeling
   satisfies each edge with probability $1/q≤1/2$ since endpoints are distinct.
   The average is below $1-ε$, so some labeling fails. This uses nonemptiness.
3. **Alphabet.** Constant families embed any original reduction. There is
   also a lift with genuinely unbounded alphabet, conditional on that reduction.
   At length $n$ attach $k=\lfloor\log_2(n+2)\rfloor$ extra bits to each label.
   Replace every shift $a$ by $(a,0^k)$. Every labeling projects to an old
   labeling satisfying at least the same edges. Conversely, appending zero
   everywhere preserves the exact satisfied set. Thus the optimum is unchanged.
   Simplicity and nonemptiness are inherited. The new dimension is $s+k$
   and the alphabet size is $q 2^k ≤ q(n+2)$. A single machine can count
   the input bits and expand each table using the old image and the unchanged
   suffix. Even in unary this takes polynomial time, with quadratic table
   length in the new alphabet size. This recoding is a mathematical argument.
   Changing just the alphabet field is ill-typed because `Fin` and `Instance`
   still expect natural numbers.
4. **Construction.** Erasing computation and tape certificates permits arbitrary
   total maps. For any fixed errors, take a perfect YES game and a low-value NO
   game and branch on satisfiability. Add $2^n$ isolated vertices. Values and
   simplicity persist, while even the unary vertex count now precludes polynomial
   output time for this constructor. Low-value games exist independently of the
   claimed reduction. Pick a power of two $q$ with $1/q<δ$. Assign independent
   uniform shifts to the edges of $K_{m,m}$. For a fixed labeling the count is
   binomial with $m^2$ trials and success probability $p=1/q$. For small $t>0$,
   $r=(1-p+p\exp(t))\exp(-δt)<1$ by the derivative at zero. Markov's inequality
   bounds the chance of exceeding $δ$ by $r^{m^2}$. The union bound
   $q^{2m}r^{m^2}<1$ holds for sufficiently large $m$. This gives an elementary
   existence proof without assuming a particular decision-time lower bound.
5. **Soundness.** On one identity edge the counts are $1,0,0,1$. Unequal
   labels witness low value even on a perfectly satisfiable game. Equal labels
   refute universal soundness. Returning that edge constantly meets the weaker
   two-sided contract.
6. **Relations.** Recode each permutation as its Boolean graph. Fixed $q$
   permits a finite-state expansion of the table, preserving every labeling's
   satisfied count and polynomial output time. The mathematical recoding has
   no Lean TM2 composition proof here. The mutant serializes every table bit
   and removes the translation obligation, since translations force bijectivity.
   A universal relation admits two outputs for the same input and cannot be
   the graph of a permutation.

## Unit-cost audit

Each query reveals one normalized slice. The bank is the endpoint header,
language definition, parameter and constructor fields, machine fields, gap
fields, and constraint type plus satisfaction. No names identifying a case
are returned. The machine fields also expose the alphabet edit because the
dependent constructor needs the identity output codec on bits. This minimum
is specific to that serialization and query bank.

| Budget | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Best fixed or adaptive accuracy | 1/2 | 2/3 | 3/4 | 5/6 | 11/12 | 1 | 1 |
| Fewest indistinguishable mutants | 6 | 4 | 3 | 2 | 1 | 0 | 0 |

The unique minimum distinguishing set omits the parameter query. Each of
the other five is necessary for one mutant. All 64 subsets and an independent
adaptive recurrence with a stop action agree. Along the original's transcript,
a deterministic policy asks a fixed sequence. Every mutant giving those answers
follows exactly that path. All other paths contain only mutants. Asking the
original-path questions nonadaptively and rejecting any mismatch attains the
same optimum. This argument uses a single original, binary fidelity and a
worst-case query budget. It need not extend to expected cost or multiple originals.

## Compiler evidence and limitations

The pinned [archive](../fixtures/external/cpf08/) is from
[openai/math at 7ef5c0cc5ca4b0e072b7a050fca09ab24bc6fa3a](https://github.com/openai/math/tree/7ef5c0cc5ca4b0e072b7a050fca09ab24bc6fa3a/lean/OAI/Computability/UniqueGames).
The receipt lists all Git blobs and local SHA-256 hashes.
Use [the ledger](../output/evaluation_cpf/cpf08/history.md) for failures and
prior evidence boundaries. Edited copies are generated in scratch directories.
They preserve even stale upstream prose to isolate source changes. The archived
license applies to the original sources. CPF-08 edits are identified by their
generated diffs and [generator](../src/spiral_ln/cpf08_sources.py).

| Lean 4.34.1 check | Observed result |
|---|---|
| Nine independent full Model compiles, each in its own module tree | Eight objects, including the hidden error variant and the false completeness type. Two Nat mismatches in the unapplied control, exit 1 |
| Shared-import Lean frontend | Same nine outcomes, eight constructor and axiom queries accepted, both conditional endpoint proofs accepted |
| Downstream checks | Six original controls accepted, eight edited versions rejected |
| Unmodified and existential-error Theorem files | Both exit 1 on missing compiled OAI imports. Endpoint bodies never reached |
| CPF-08 decision lemmas | Three compiled, three [axiom reports](../output/evaluation_cpf/cpf08/axioms.txt) within the allowlist |

The [downstream module](../fixtures/external/cpf08/MachineBinaryInputReductionLemmas.lean)
supplies three exact proof slices. The original malformed-input proof fails
when source decoding vanishes, when the soundness quantifier changes or when
the error bound comes from the record. The coordinate proof fails on the
dependent family. The translation proof loses both fields. Three additional
CPF-08 probes test the machine fields, existential projection of completeness,
and a caller requesting the universal error guarantee. The universal-completeness
control can still yield an existential proof by choosing a labeling. The caller
consumes the conditional endpoint with exactly the same code in both runs.
Lean reports that the existential pair has the wrong type for this caller.
Each primary case links to a failed consumer of that exact edit. Each rejection
says that this code failed, without settling truth of the edited theorem.

The conditional proofs use the complete original model and replace the
upstream helper reference with a local premise of its declared type. Their standard axiom reports are relative
to that premise. No proof of the premise follows. The full 472-module source
closure was counted from direct OAI import lines, with no closure build,
Comparator replay, downstream proof repair or unconditional axiom extraction.
No Lean object or shared state crosses from a mutated model to a theorem replay.

## Evidence scope and reproduction

The [development diagnostic](../output/evaluation_cpf/cpf08/preflight.json)
treats the one public theorem as one root with six pairs (12 weighted positions).
There is one descriptive contrast, adding the record, with observed gain 1/3
and duplicate-header sham zero. The floor and measurement step are 1/12.
The two confirmation slots are a planner placeholder. There is no physical
dose, model, causal control, sealed readout or estimable power. All cases
were visible during design. The report gives `AUDIT_PROVENANCE`,
`PILOT_SIGNAL_ABOVE_FLOOR` and a **BLOCKED** statistical gate. Root independence
is unverified, the readout unsealed, sham calibration absent, the pilot too
small and confirmation underpowered. Verify independent development roots
and reserve fresh sealed cases before contemplating empirical inference.
The exact panel and engineering checks stand separately.

With Python 3.12 and the repository test environment, run from the root.

~~~sh
python -m pytest -q tests/test_evaluation_cpf08.py
python scripts/check_receipts.py --only cpf08
python scripts/verify_evaluation_cpf08.py --patches /tmp/cpf08-patches --output /tmp/cpf08.json
python skills/evalmath-mechinterp-power/scripts/preflight.py --pilot configs/cpf08_development.json --report --strict
~~~

The receipt checks archived observations without invoking Lean. The preflight
exits 2 by design. For fresh compilation supply the absolute path to the
installed Lean binary, a new work directory and an existing `LEAN_PATH` for
Mathlib `d13f23b723b8a846827a245b89c10fc7d3f11612` and its dependencies.
From an already populated EvalMath Lean environment one can run the following.

~~~sh
cd lean
lake env lean -DautoImplicit=false FeedbackChannel/CPF08.lean
lake env python ../scripts/replay_cpf08.py --lean "$(lean --print-prefix)/bin/lean" --work /tmp/cpf08-fresh
~~~

The replay writes logs and evidence before reporting the two failed imports
with exit 2. A different endpoint outcome requires separate review. Running
with the actual prebuilt OAI closure is a stronger test. Keep it isolated from
the edited objects. The replay script never downloads dependencies.
