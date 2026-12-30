# LDT-COMP-01: intervention-relative compactification

Evidence levels: elementary algebraic identities; synthetic mechanism results; exact finite checks. No learned model, judge or Lean kernel was run. The branch adds a self-contained diagnostic generator and rational oracle.

## Motivation and scope

Functional decision theory asks about the outputs of a mathematical decision function. Related but distinct agents motivate intervention on a shared computational representation. This is not solved by declaring that two models with common ancestry are logically coupled. A causal edit to a specified computational graph is an operational experiment, not automatically a semantics for counterpossibles.

Related literature: Yudkowsky and Soares, Functional Decision Theory (https://arxiv.org/abs/1710.05060); Beckers and Halpern, Abstracting Causal Models (https://doi.org/10.1609/aaai.v33i01.33012678); Beckers, Eberhardt and Halpern, Approximate Causal Abstractions (https://proceedings.mlr.press/v115/beckers20a.html); Oesterheld, Robust Program Equilibrium (https://longtermrisk.org/research/robust-program-equilibrium/). Novelty of the general mathematical ideas is not established.

## Results

1. Fix a common nonempty intervention menu I and reference i0. For each structural hypothesis h, let v_h(i) be expected utility. The vector sigma_h(i)=v_h(i)-v_h(i0) is equal across hypotheses iff every intervention's regret is equal, because r_h(i)=max_j sigma_h(j)-sigma_h(i) and sigma_h(i)=r_h(i0)-r_h(i). It defines the coarsest partition preserving all terminal regrets for this menu and utility.
2. If the maximum pairwise contrast error of an approximate utility vector is epsilon, any approximate optimizer has true regret at most epsilon. This is sharp; ties can attain equality. This result is a direct algebraic bound, not a causal abstraction theorem across arbitrary intervention menus.
3. Non-identification: U fair, S independent Bernoulli(q), Z=U, A=Z, B=Z if S else U. All q in [0,1] induce the same observational and physical do(A) laws; the do(Z) response contrast of B is exactly q. Behavioral agreement alone cannot identify shared-edit coupling, even with physical-action intervention data.
4. For a donation game with declared shared-edit contrast q, gain C-D = b*q-c. If gain lies in [L,H], an external lottery between fixed endpoints with C probability p has worst-case regret max(p*max(-L,0),(1-p)*max(H,0)). For L<0<H, p=H/(H-L) and regret=-L*H/(H-L). This requires the world response to an external lottery to be the mixture of endpoint responses; a predictor responding to the lottery can invalidate it.
5. For finite hypotheses with known prior, deterministic nondestructive tests used at most once and additive costs, backward induction chooses max(stop, test cost subtracted from expected continuation). The quotient preserving the joint law of the utility-contrast signature and every available test response preserves this recursion (induction on remaining tests). Preserving only the contrast marginal can lose the value of information: a binary test revealing a fair +/-1 gain has gross value 1/2; an independent test has zero.
6. Complementary tests can each have zero immediate value and positive joint value. Four uniform states with gains [-4,4,4,-4] and tests revealing either state bit give joint net value 1 at cost 1/2 each. A second fixture with gains [-4,-4,-4,8] yields net 5/4 by testing adaptively; buying both tests in every branch yields 1.

## Other exact fixtures

Newcomb: symmetric predictor accuracy a under policy intervention gives one-box-minus-two-box gain M*(2a-1)-k; physical intervention with fixed box gives -k.

XOR blackmail: fixed termite loss M, termite prior r independent of latent pay policy, letter iff termites XOR pay policy, positive support. Ex ante pay-minus-refuse gain is -fee*(1-r); physical gain given receipt is -fee; evidential difference given receipt is M-fee. Assumes no separate utility for information from receipt.

Transparent Newcomb: A=pi(B), B=A under perfect prediction. Binary identity policy has two fixed points, negation has none, constants each have one. A multiple-solution world needs a selection law; an inconsistent world needs a revised contract, not arbitrary utility.

## Reproduction

From repo root:
```sh
python src/spiral_ln/evaluation_ldt_comp.py
python src/spiral_ln/ldt_comp_gym.py /tmp/ldt-comp-packets
```

The first command regenerates output/evaluation_ldt/ldt_comp_01.json (including source SHA-256). Local run checked 15,625 quotient pairs, 20,625 optimizer cases, 101 coupling values, 15,453 lottery grid comparisons, four transparent policies and four probe fixtures, plus Newcomb/XOR assertions.

The second generates 256 packets, 128 train, 64 dev and 64 heldout by root, with public/gold separated. Families: sibling, robust, Newcomb, XOR, transparent, contrast, probe, identification. This is a smoke diagnostic, not a contamination-resistant generalization benchmark: identification and binary transparent controls repeat across splits, and other parameter collisions are possible. Gold tests numeric/label answers, not the quality or truth of explanations. Gold is reproducible from public source; keep it outside inference input. No model scores.

## Next research tranche

LDT-COMP-02: design parameter-disjoint and structural holdouts, including unknown coupling signs, noisy probes, noncommuting/destructive probes, equal observable distributions with different shared edits, and incomplete predictor contracts. Add independent enumeration for adaptive probe trees, formalize theorem 1 and 2 in Lean, test regret bounds under uncertainty in the intervention map, and audit observational versus shared-edit coupling estimates. For neural experiments predeclare candidate interventions, matched sham controls, heldout roots, uncertainty intervals and inference budgets. Measure decision regret rather than raw cooperation rate. BPD research should compare fixed depth, greedy information value, and complementary-probe lookahead at matched cost. A learned intervention model requires fresh confirmation roots before claiming transfer.
