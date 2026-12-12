# EVALSA-09: evaluation-relative scaling and structural floors

Status: handwritten finite theorems, exact integer reference, executed small tied linear recurrent neural fits. No native Baby Goblin checkpoint, GPU use, paid teacher calls or Lean certification. Companion [EVALSA-01–03](https://github.com/MoralityLabAI/EvalMath/pull/115), [EVALSA-07](https://github.com/MoralityLabAI/EvalMath/pull/121), [EVALSA-08](https://github.com/MoralityLabAI/EvalMath/pull/123), [SYNVAL](https://github.com/MoralityLabAI/DataGoblin/blob/master/papers/synthData/SYNVAL.md). Uses classical rank-nullity, uniform finite linear prediction, causal cones, and gradient training. No universal neural scaling exponent or priority claim.

## 1. Exact joint observation and memory floor

Let X uniform on F2^n, target Z=HX with r independent rows, available information Y=AX with rank s. Let k=dim(row H intersect row A)=r+s-rank([H;A]). Z is uniform on F2^r; conditional on Y it is uniform on an affine coset of H(ker A), whose dimension is r-k. There are 2^k disjoint such cosets, equally likely. A final encoder observes Y and transmits at most M integer bits to a decoder with no other gain-dependent side information, shared seed independent of X, fixed task parameters and no feedback. Then optimal exact-match success is
    P*=2^(min(k,M)-r).
Upper bound 2^(k-r) from the conditional MAP probability; bound 2^(M-r) because a fixed deterministic decoder has at most 2^M distinct outputs and Z uniform. Conditioning on independent randomization preserves the bounds. Achieve both by assigning one representative syndrome to each of min(2^k,2^M) distinct cosets; send its code when observed coset matches, otherwise any existing code. This is a finite bit-capacity theorem, not a bound on real activation width or parameter count. Codebook/program description and the cost of computing the encoder are separate. The exact fit requires an architecture capable of implementing this map, and hard bottleneck access assumptions; latent continuous real values or input/KV bypass invalidate the bit bound.

Generalization: concatenate independent uniform mechanism variables H0 and task variables X, with independent linear train observations A_H H0 and task observations A_X X and block-diagonal target maps. Then k=k_H+k_X, r=r_H+r_X, so data exposure and inference visibility combine additively in the target rank before a common M-bit cut. If decoder retains training data or task observations through a bypass, condition on that information and redo the bound; weights can themselves be such a bypass. For a single graph syndrome, EVALSA-07 supplies k(d) from the cycle rank of the actual causal cone. Additional data cannot overcome the fixed oracle floor when the unobserved test variables are independent of training data. This is an oracle envelope on finite problems, not a claim of monotone learned scaling.

Exact check: enumerate all subsets of nonzero observation forms for n=1..3, all target ranks 1..n and bit caps 0..r. Independently enumerate all decoder output subsets of admissible cardinality and maximize their conditional correct counts. 1196 configurations and 63642 output-set checks passed.

## 2. Effective exposure and saturation

Let an unknown p-bit mechanism be uniformly distributed, and each independent training observation disclose the exact dot product with a nonzero uniformly sampled row a in F2^p. Conditional on acquired rank j, the next row increases rank with probability (2^p-2^j)/(2^p-1), otherwise it repeats the span. Thus C_(N+1,j)=(2^j-1) C_(N,j)+(2^p-2^(j-1)) C_(N,j-1) counts ordered length N+1 sequences of rank j, with C_(0,0)=1 and out-of-range terms zero. Normalize by (2^p-1)^N. A uniformly random fixed nonzero target t is in the acquired span with conditional probability (2^j-1)/(2^p-1); by GL symmetry this also holds for any fixed nonzero t when rows are IID uniform. Its expected target error equals half the probability it is not in span. Rank saturation measures new independent constraints in this model. Repeating a row yields zero additional identification rank even though repeated exposures may change a trained neural model. Adaptive, noisy, correlated or natural-language examples require a separate model. No equivalence to token counts is implied.

18 exact recurrence vs direct enumeration checks across 19978 row sequences. Illustrative p=8:

| Observations N | Expected rank | Expected target error | P(full rank) |
|---:|---:|---:|---:|
| 0 | 0.0000 | 0.500000 | 0.000000 |
| 1 | 1.0000 | 0.498039 | 0.000000 |
| 2 | 1.9961 | 0.494133 | 0.000000 |
| 4 | 3.9571 | 0.471259 | 0.000000 |
| 8 | 7.1713 | 0.191681 | 0.299140 |
| 12 | 7.9412 | 0.014697 | 0.941720 |
| 16 | 7.9963 | 0.000916 | 0.996350 |
| 24 | 8.0000 | 0.000003 | 0.999986 |
| 32 | 8.0000 | 0.000000 | 1.000000 |

## 3. Executed recurrent student pilot

Architecture: tied local linear filter on a directed chain. Input h_i^0=e_0 x_i, x_i in {-1,+1}; shared update h_i^(t+1)=A h_i^t+B h_(i+1)^t; root logit v^T h_0^d. No input bypass or bias; parameter count 2w^2+w. Target label is 1[x_3=+1]. Root sees only input indices 0..d. Hence exact balanced population/test accuracy at d<3 is 1/2 for every learned predictor. At w=1,d=3, choose A=0,B=1,v=1. For w=4,d>=3, B shifts e0->e1->e2->e3->0 and A projects onto e3; v=e3. This implements exact delayed routing for every d>=3, with finite explicit coefficients (checked d=3..6). For w=1,d=5, coefficient vector is v*(a+bz)^5. For the magnitude of the coefficient at z^3 divided by total absolute coefficient sum, maximum over nonzero a,b is binom(5,3)*(3/5)^3*(2/5)^2=0.3456, below 1/2. Therefore some uniform sign assignments necessarily yield wrong predictions for any nonzero scalar filter (if all coefficients zero or target coefficient zero accuracy is 1/2; if target coefficient negative, the target-aligned worst case still produces errors). In particular accuracy <=31/32 by at least two distinct wrong assignments among 64 equally likely visible patterns (paired signs). This is a coarse capacity upper bound for this specific tied linear class, not an optimal fitted scalar accuracy theorem. Increasing depth can shrink representability for a fixed tying pattern.

For computational efficiency use the exact coefficient recursion C_j^(t)=A C_j^(t-1)+B C_(j-1)^(t-1); logit=sum_j x_j v^T C_j^(d). Backpropagate the analytic gradient through this recurrence. It equals ordinary chain computation for the root with enough nodes. Finite differences check 147 parameter derivatives, max absolute error 4.786e-11. Train with 300 full-batch Adam steps per fit, lr=.025, gradient norm clip 5; widths 1,4; depths 1,3,5; nested train root counts 8,32,128; three fixed seeds (17,43,91). Train pool all 8-bit patterns whose bit7 is zero; test bit7=1 with all lower seven bits exhaustively enumerated. The last bit is deliberately inaccessible to every model, ensuring exact uniform visible and target marginals and disjoint full bit strings. This is a nuisance-tag split, **not a structural generalization or natural distribution holdout**; test contains all visible patterns and can repeat training-visible combinations. Test labels never used for fitting. No hyperparameter search; no claims of statistical uncertainty beyond three seed ranges in receipt. Different N changes processed examples at fixed update count; comparisons are not equal-FLOP, equal-token or equal-data across width/depth/N. Exact chance-floor checks and explicit achievable routes are independent of training. Cost of coefficient reuse in this implementation is not native inference cost.

54 gradient fits, 16200 optimizer updates and 907200 processed training example presentations. Group means across three seeds; full seed receipts include coefficients, accuracy and log loss:

| Train roots | Width | Depth | Params | Mean distinct visible patterns | Test accuracy | Test NLL |
|---:|---:|---:|---:|---:|---:|---:|
| 8 | 1 | 1 | 3 | 3.333333 | 0.5000 | 1.2189 |
| 8 | 1 | 3 | 3 | 6.666667 | 1.0000 | 0.0000 |
| 8 | 1 | 5 | 3 | 7.666667 | 0.6771 | 5.4740 |
| 8 | 4 | 1 | 36 | 3.333333 | 0.5000 | 1.3599 |
| 8 | 4 | 3 | 36 | 6.666667 | 1.0000 | 0.0000 |
| 8 | 4 | 5 | 36 | 7.666667 | 0.8542 | 33.5944 |
| 32 | 1 | 1 | 3 | 4 | 0.5000 | 0.7193 |
| 32 | 1 | 3 | 3 | 15 | 1.0000 | 0.0001 |
| 32 | 1 | 5 | 3 | 28.666667 | 0.7292 | 0.4889 |
| 32 | 4 | 1 | 36 | 4 | 0.5000 | 0.7193 |
| 32 | 4 | 3 | 36 | 15 | 1.0000 | 0.0000 |
| 32 | 4 | 5 | 36 | 28.666667 | 1.0000 | 0.0000 |
| 128 | 1 | 1 | 3 | 4 | 0.5000 | 0.6931 |
| 128 | 1 | 3 | 3 | 16 | 1.0000 | 0.0001 |
| 128 | 1 | 5 | 3 | 64 | 0.7708 | 0.4863 |
| 128 | 4 | 1 | 36 | 4 | 0.5000 | 0.6931 |
| 128 | 4 | 3 | 36 | 16 | 1.0000 | 0.0000 |
| 128 | 4 | 5 | 36 | 64 | 1.0000 | 0.0000 |

Interpret only the measured toy grid. More visible patterns can reduce estimation error when the actor can exploit them. Depth/width/optimization can also produce failures above the information frontier. A scaling law fitted to a single trajectory cannot separate parameter, data, depth and optimization effects. The parameter count here is a count of trainable scalar weights, not bits of retained state. The latent state is real-valued; section 1 is not applied to it as an M-bit bottleneck.

## 4. Native DataGoblin scaling protocol

Use actual checkpoint digests and exact cumulative nonpadding processed tokens, supervised labels, recurrent visits, loss, optimizer state and corpus lane exposure. Freeze a common eval set with source-root separation, fixed decoding and verifier. Record task-relative lower bounds only where architecture masks/state interface certify them (e.g. a local graph actor); for ordinary global-attention LM tasks use oracle floors or chance controls only if independently justified. Cross native supported depths on each checkpoint (and actual allowed parameter widths if training matched actors), include fixed-depth and cost-matched adaptive controllers. Baseline ordinary language NLL and task family accuracy; paired independent root/seed uncertainty. Do not treat visits as generated tokens, apparent width as finite-bit memory, or training-corpus size as unique information. Keep inference cost in actual wall time and FLOPs. Inspect rank/coverage and dedup proxies within synthetic procedural lanes; measure empirical gain on equal processed-token and label/root controls. For diminishing returns fit a constrained descriptive envelope E(N)=E_floor+a*(N+N0)^(-alpha), compare exponential and log-saturation alternatives on held-out checkpoint exposures. Floors fixed by justified task/model assumptions or estimated from separate data; do not fit a free floor and exponent to a few points and extrapolate orders of magnitude. Cross depth/exposure/architecture factors where resources allow; if collinear report nonidentifiability. Do not predict the 1B/5B/10B token milestones from this toy. A larger pretrain run needs measured native checkpoints and resource access; no such run performed.

## 5. Reproduce

node research/evalsa09/run.mjs --check (Node >=20). Exact discrete assertions, finite-difference gradient checks, fixed seeds and receipt comparisons with numeric tolerance for floating calculations. All reference calculations executed before commit. No dependencies.
