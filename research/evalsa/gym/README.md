# EVALSA teacher gym v0.1

Tasks: 169; train 58, dev 53, test 58. This is a size-transfer split (capacity n ranges, graph row counts, state-space sizes differ). It is not an isomorphism-certified holdout across all families: a larger machine may contain embedded smaller behavior. Keys are intentionally separate files; do not put them in a teacher prompt. Public test data is for regression; final blind eval requires unpublished roots.

## API contract
Send one JSON task from tasks.json plus the family instruction below. Require JSON response {"id": "...", "answer": {...}, "explanation": "A derivation identifying assumptions, intermediate steps, and where the claim would fail."}. No external tools needed. Alphabet order A,B,C; a word AB executes A then B; suffixes are searched by length then lexicographic order. Null means no witness or undefined response. State numbers are zero-based. Every map array lists destination by source index. Use only exact integer arithmetic.

| Family | Answer fields and task |
|---|---|
| capacity | classes, bits: n independent binary facts, with no later access; modes all=arbitrary indexed query, parity=sum mod 2, weight=sum, first=first bit, adjacent_xor=vector of adjacent XORs. |
| conflict | colors, bits: rows of partial response vectors, null undefined. Find chromatic number and minimum fixed bits for exact one-shot answers. |
| quotient | partition, classes, witness: partition of states preserving all q outputs after words of length <= depth; class labels numbered by first state occurrence. Find first distinguishing suffix for pair. Empty word allowed. |
| schedule | classes, witness: number of equivalence classes of distinct permutations of multiset at suffix horizon depth, across all initial states. Witness for u vs v: first suffix then lowest state, object {suffix,state,left,right} with observed values, or null. |
| commutator | left_state,right_state,current_gap,future_gap,first_witness: compare AB to BA from x with indicated a,b and suffix; absolute readout gaps; shortest lexicographically first distinguishing suffix of length <=3 or null. |

## Scoring and data recipe
Run `node research/evalsa/run.mjs --score responses.json` for an array of responses. Exact answer equality (key order ignored) and explanation presence are separate flags. A nonempty explanation is not proof of fidelity. Require independent rubric review: correct formal model, derivation of every field, valid assumptions, counterexample or scope boundary. Quarantine inconsistent explanations even when final answers match. Log teacher model, temperature, prompt version, response hash, root id, split, exact score and reviewer decision. Only validated train traces enter DataGoblin; never train on dev/test. Dedup by source and structural root before serialization. Do not train on hidden key or scorer outputs as if they were teacher reasoning. No API calls made here.
