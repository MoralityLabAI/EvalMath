# VESC-06/08B: independent evidence acquisition and persistent faults

Evidence: elementary decision-theoretic identities, exact finite synthetic control, no learned-agent or empirical scale-transfer claim. Companion: Compactification-Theory VESC08.md.

## Static information value

Let a persistent source be faulty with probability g. Over a fixed future segment the incremental loss from a bad source is W>=0 (relative to a clean source under the specified local trajectory). A perfect replacement costs a>=0. Without testing, optimal incremental cost is min(gW,a). A perfect diagnostic costing d reveals the fault before the replacement decision; its expected incremental cost is d+g min(W,a). Its gross value is min(gW,a)-g min(W,a), always nonnegative. Acquire it when its value exceeds d. For W>a, the gross value is g(W-a) when gW<=a and a(1-g) otherwise. For W<=a the value is zero. With a noisy diagnostic the cost is d+E[min(G_post W,a)], where G_post is the posterior fault probability. This uses the concavity of the minimum of two affine functions; it is the same one-step information-value identity as VESC-04. The exact example g=1/5,W=4,a=1/2,d=1/20 gives blind cost 1/2, diagnostic policy cost 3/20.

## Dynamic model

G,L are hidden binary global and local faults; a decision fails iff G or L. The global fault persists, while a clean local state becomes faulty after each decision with probability p; local faults persist. At every step the controller can pay d for one symmetric noisy observation of G (error e), then optionally pay c for a perfect local reset and/or a for perfect source replacement, then make a decision. The diagnostic does not repair anything. No outcome feedback is provided. Costs share one unit of decision utility; expected loss plus expected charges is minimized, with lower expected charges breaking ties. Operations use no decision slots. Initial faults are independent; conditional independence is preserved by the stated observation and transition kernels, and known actions.

The remaining horizon and pair of posterior probabilities (g,l) form a sufficient controlled belief state. Given reset choices r,s in {0,1}, put g'=(1-s)g and l'=(1-r)l. Immediate expected failure is 1-(1-g')(1-l'); next belief is (g',l'+(1-l')p). The no-test value is the minimum over permitted repairs of immediate failure + rc+sa + future value. For the diagnostic value, w=P(signal=1)=g(1-e)+(1-g)e, and posterior g_1=g(1-e)/w, g_0=ge/(1-w); omit zero-probability branches. Minimize d plus the expected no-test value at these updated beliefs against the no-test value without the signal. The Bellman recursion is exact by induction on remaining decisions.

Without source replacement, G never changes and a decision fails on every path on which G=1. Thus expected failure count is at least Tg, even with local repair and informative diagnostics. This is a statement about this specified fault model, not a universal law of certificate systems.

The two-marginal representation requires independence. With g=l=1/2, perfectly correlated faults yield failure 1/2, independent faults 3/4, and perfectly anticorrelated faults 1. A controller that drops dependence can therefore lose one-step evaluation fidelity; unrestricted joint beliefs require the four masses, rather than only the two marginal probabilities.

## Executed exact census

The independent oracle uses unnormalized four-state probability masses and explicit latent-state transitions rather than the factored posterior recursion. 216 parameter cells compare the two oracles, varying horizons 1–3, priors, diagnostic error and action menus. 108 common-mode lower-bound checks, four longer-panel order checks and one static check produce 329 assertion groups. Three targeted pytest tests passed locally.

Longer panel uses g=1/5,l=0,p=1/5,c=1/4,a=1/2,d=1/20,e=1/10. Expected total cost (failure count + spend):

| T | Local only | Source replacement, no diagnostic | Adaptive diagnostic and repair |
|---:|---:|---:|---:|
|1|1/5|1/5|1/5|
|2|14/25|14/25|52/125|
|4|137/100|23/20|451/500|
|8|299/100|41/20|1149537/625000|

At T=8 the adaptive policy reduces total cost by about 38.49% versus local repair and 10.28% versus the blind source menu. It actually incurs slightly more expected failures than the blind source menu (0.8512712 vs 0.8), saving enough acquisition charges to compensate. This makes the cost-fidelity tradeoff explicit. The panel is illustrative and not a fitted effect size.

Reproduce from repository root:
    python scripts/check_receipts.py --only vesc_audit
    PYTHONPATH=src python -m pytest -q tests/test_vesc_audit.py

Next gates: imperfect replacement, informative local symptoms, correlated sources, cost of certificate retrieval, and hard pathwise rather than scalarized expected budgets. These must be declared in the interface before comparing policies. Real evidence requires externally acquired, source-independent labels; more copies of a shared certificate are insufficient in this model.
