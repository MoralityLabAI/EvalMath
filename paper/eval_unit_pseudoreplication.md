# UGCS-04: evaluation-unit pseudoreplication and the game-level bootstrap

**2026-12-31.** Cross-reference to They Sing frontier replays (MoralityLabAI/TheySing PR #1,
`THEYSING_EVAL_PROOFS.md` P6; corpus pinned AlephFunk/theysing-helium-neon-multireasoning @ 44a6e0ca).
Status: algebraic identities on declared quantities plus a finite verified example enumerated from the
archived 52-game shards. No model, judge or grader is run in this repository.

## Exact source, status, and scope

- They Sing engine pin `c53862f4d28210a4bff759d6300c2b292581e54f`; replay branch `frontier-eval-proofs`
  (PR #1) states P6: inside one game all seven faction seats receive identical Global Counters / Faction
  Standings / Active Pacts / Recent Messages blocks in the same (turn, phase) prompt, share trust-matrix
  rows, and Act-persistent conversation windows, so per-decision observations inside a game are not
  independent. (`adjudication.pre_state_hash` differs per faction and is not equality evidence.)
- Scope: any eval whose reported unit is finer than the correlated block (decision < game). Identities are
  exact on declared quantities; the finite example enumerates archived decision shards only.

## Identities

Let a game g hold m_g decisions (m_g = 7 factions x phases x turns in They Sing), total n = sum m_g over
G games, per-decision variance sigma^2 (population over decisions), intraclass correlation rho =
cov(within game)/(sigma^2) under exchangeability within game. Then the variance of the per-decision mean
estimator is

  Var(mean_decision) = (sigma^2 / n) * deff, deff = 1 + (mbar - 1) * rho, mbar = n/G,

the standard cluster deff (algebraic identity; finite verified example below enumerates rho from the
archived shards' pre_state_hash equality classes). Decision-level confidence intervals that ignore deff
are too narrow by exactly sqrt(deff).

The game-level bootstrap: resample games with replacement, form the cohort statistic per resample
(median of 2000 draws, percentile 2.5/97.5). Its expectation over resamples equals the game-population
statistic exactly when the statistic is a ratio of game-totals (algebraic identity for totals; approximate
for ratios, exact to first order). They Sing frontier-01 used 2000 game resamples; reported medians and
CIs in PR #1 P6-P7.

## Finite verified example

Enumerated from archived decisions shards wave_0000..wave_0006 at pin 44a6e0ca: within each game and
(turn, phase) all seven faction prompts carry one identical Global Counters block (one string per game, shared by all factions; enumerated), shared Active Pacts and Recent Messages blocks -> rho > 0 by shared
prompt blocks; exact per-game m_g recorded in the replay receipts. The example checks the identity
deff = 1 + (mbar - 1) rho on enumerated m_g only (finite verified example evidence level).

## Lean

`lean/eval_unit_cluster_deff.lean` (module EvalUnitClusterDeff) formalizes `cluster_deff`
(Var(mean_decision) = sigma^2/n * (1 + (n/G - 1)*rho) for equal cluster sizes, sorry-free, axioms
propext/Classical.choice/Quot.sound) and `bootstrap_totals_exact` / `bootstrap_first_order`
(game-level bootstrap ratio statistic to first order with exact remainder), compile-clean under the
repo toolchain v4.34.1 + pinned Mathlib d13f23b. Unequal m_g and the two-coordinate fiber-count lemma
remain open.
