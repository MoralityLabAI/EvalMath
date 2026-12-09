# EBM-02: Continuation-sufficient episodic memory

Evidence: algebraic identities under the declared observation contracts; finite verified example on 35,722 worlds, 430 location maps, 15 parameter configurations. Neural transfer: UNTESTED. Builds on EBM-01.

Let A be an arbitrary permutation of k>=1 objects onto k cues, and B any map from cues to m>=1 locations, with labels 0..m-1. A current query x returns B(A(x)). For each cue c, a write continuation sets B(c) to a common reserved sentinel -1, then queries all objects. Every write continuation starts from the original state; the sentinel is independent of the world. The complete signature includes the original answers and all k write branches.

## Exact minimal state counts

With encoder access to both A and B and no decoder side information, deterministic zero-error current-query memory requires exactly m^k states. The current signature ranges over every location vector (take A=id), and is itself a sufficient encoding. For the full write bank the unique object that returns the sentinel on branch c is A^{-1}(c), so the bank recovers A. With A and the current signature it recovers B. The signature is therefore injective, and the complete pair is a sufficient encoding: exactly k! m^k states. These are lower and upper bounds by counting distinguishable signatures; the fixed-width binary capacity is the ceiling of log2 of the state count. The difference in log-state capacities is log2(k!), not necessarily the difference of rounded bit widths.

For a fixed externally known B, the current signature has k!/prod_l n_l! possibilities, where n_l counts the cues mapped to location l. Each signature has prod_l n_l! preimages in A. If the encoder knows B it may encode the signature index; if B is unknown to the encoder and may be any map with m>=2, any two distinct permutations can be separated by some B and the encoder needs k! states. For m=1 current queries require one state. The write bank requires k! states for every fixed B, including m=1, since its sentinel is outside the original alphabet. These statements assume exact deterministic decoding and all continuations; they give no neural-dimensionality bound.

For independent uniform A and bijective B available to the decoder, an encoder storing only A(0) guarantees the immediate query at object 0. Conditioned on that cue and B, exactly (k-1)! equally likely permutations remain; full-signature exact-match accuracy is 1/(k-1)!. This is a separate bijective reference contract, not a claim about the m<=3 alias maps in the census. More generally, for N equiprobable signature classes and an encoder with unrestricted signature access and M deterministic message states, full-signature success is min(M,N)/N: at most one correct class per message and the bound is attained by assigning distinct messages to min(M,N) representatives. This last bound assumes no extra decoder side information.

Witness: A=(0,1,2), A'=(1,0,2), B=(0,0,1). Their immediate signatures coincide, but the branch writing cue 0 distinguishes them. The full bank is a sufficiency test under this contract; minimality of the number of probes is not claimed.

## Replay

PYTHONPATH=src python -m pytest -q tests/test_evaluation_episodic_continuations.py

PYTHONPATH=src python -m spiral_ln.evaluation_episodic_continuations > /tmp/ebm02.json

Compare against output/evaluation_episodic_binding/ebm02.json. Local focused run: 7 passed. Global receipt registry and full-suite testing remain outstanding. No Lean formalization.

## CLV-01 / empirical gate

Constructive lane: algebraic counting and finite oracle independently scoped to the declared toy. The 35,722 worlds are exhaustive synthetic cases, not independent empirical roots. No model, sham or fit was run. Empirical lane: UNTESTED; n_units=0, n_cases=0; pilot_observation absent; verdict not evaluated; statistical_gate not evaluated; confirmation_authorized=false. Next action: develop a root-disjoint natural-language continuation benchmark, register effect, dose and control family, collect independent development outcomes and run the repository preflight --report --strict. No confirmation set generated or opened. This stage introduces a reserved sentinel rather than naturalistic overwrite semantics; chronology, ambiguous cues and conflict policies remain open.
