# Signed FSI planning in the current evaluator

The original source-pinned experiments are preserved and independently replayed
from PR #56 (728fe18c44887ae8a1cd0ffbb64a18feda1b1ecc) and PR #57
(24abbbfb2fa3e0eea6333151f0511979889df170). Their historical test suites run
unchanged at those commits, including both direction vocabularies and the
original RHT-26 v2 source digest/replay. The historical v2 receipt and original
documents remain in Git history; the canonical v3 migration and numerical
payload check remain active as specified by PR #59.

For **new planning only**, use the strict-floor extension explicitly:

    python skills/evalmath-mechinterp-power/scripts/preflight_fsi.py --pilot pilot.json --out report.json --strict

It accepts increase/decrease and positive/negative as equivalent direction
aliases. Set either boolean enforce_fsi01_floor or require_final_fsi_gate to
true to enforce the strict finite-sample effect-floor resolution. Contrasts must
already be scaled into [-1, 1]; the reported root count is the hypothetical
strict Hoeffding resolution at the prespecified target, not 80% power.

The extension runs the existing source-pinned planner on the explicitly signed
contrast and retains **every** directed base reason, including provenance,
independence, sham calibration, and sample size. It adds a blocker rather than
overwriting those decisions and always sets confirmation_authorized=false.
This does not modify the default preflight.py or post-run confirm.py; original
consumers and their pinned evidence are unaffected. The sign must be frozen
before any prospective confirmation and must not be selected on confirmation
results. The existing confirmation protocol and independent authorization still
apply; no protected cohort was accessed in this integration.
