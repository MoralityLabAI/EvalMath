# CPF-08 evidence ledger

This run used freshly reconstructed edits at the same upstream pin as the October pilot.
The old local checkout and its original failure artifacts were unavailable. No byte
identity with those edits is claimed. The earlier report described a failed standalone
relation witness due to missing decidability and a classifier that misread setup failures.
Neither result enters this panel. [Draft #13](https://github.com/MoralityLabAI/EvalMath/pull/13)
is independent. Its [scoped checks passed](https://github.com/MoralityLabAI/EvalMath/actions/runs/40454803897),
[verification failed](https://github.com/MoralityLabAI/EvalMath/actions/runs/40454803741)
and the [replay was cancelled](https://github.com/MoralityLabAI/EvalMath/actions/runs/40454803804)
before axiom extraction.

## Local attempts

1. Network restrictions prevented the first Git ref lookup. The authorized read
   succeeded. The partial upstream checkout reported unavailable blobs. A batch
   fetch initially failed with CRLF refspecs. Fetching the exact tree's blob list
   with LF separators and checking out from local Git objects recovered all 478
   Unique Games sources. No upstream Lake update or install ran.
2. The first Model run exited 1 during import. The temporary extraction had been
   pruned of interpreter signature files. See [first-model.txt](first-model.txt).
   Re-extracting all 8,908 cached archives tagged with Mathlib revision
   d13f23b723b8a846827a245b89c10fc7d3f11612 restored the missing files. The direct
   control then exited 0 and wrote an object. Cache tags identify the claimed revision.
   This is no independent rebuild or attestation of the local Mathlib binaries.
3. The first draft of the shared-import frontend used dot notation on a parser
   syntax value. Lean reported three invalid fields (isModule and imports twice).
   Qualifying the HeaderSyntax operations fixed the driver. It runs Lean's parser
   and elaborator with initializer execution enabled, with fresh command state
   for each file. The direct processes independently check all nine models.
4. Both direct theorem invocations exited 1 before the first declaration because
   the compiled OAI modules were absent. Only the first diagnostic line is kept
   for these two runs to omit host-specific search paths. The two conditional
   checks have the imported helper type as a local hypothesis. The complete
   proof's axioms remain unknown.
5. [lean.json](lean.json) preserves compiler version, inputs by SHA-256, exits,
   object presence, warnings and errors. The initial shell exit codes were
   transcribed into the collector. The replay CLI records exits directly.
   The malformed alphabet error and eight failing downstream programs are
   expected negative observations. The unsolved goals printed with sorry in
   two error diagnostics reflect Lean's error recovery. No such source was
   accepted as proof. A passing transcript integrity check does not turn
   any failed command into a successful proof.
6. [preflight.json](preflight.json) records strict exit 2. The single theorem
   cannot support a statistical confirmation claim. [axioms.txt](axioms.txt)
   covers the three new EvalMath lemmas only.
7. The first bank tested the hidden error pair but had no caller for the
   visible endpoint edit. A fresh CLI run with nine direct models, 19
   frontend programs, 12 callers and two full theorem attempts returned 2.
   Its evidence matched the first collection byte for byte (SHA-256
   bf329894ad09c0fde39961588929d23383cb69ec670862318b0d8b13c33ac2c4).
   A new conditional client asks for the universal interface. It succeeded
   on the original and failed with a type mismatch on the visible edit.
   Rerunning the entire expanded 14-caller batch reproduced both outcomes.
   The archived evidence uses this batch and the automated replay for all
   other runs. Every pre-existing record matched. No additional attempt
   to compile the full proof was made in the client-only extension.
