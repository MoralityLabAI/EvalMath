import FeedbackChannel

/-! Prints the axioms each published theorem depends on. Every theorem listed in CLAIMS.md appears
here; the expected output is only `propext`, `Classical.choice` and `Quot.sound`. -/

#print axioms FeedbackChannel.Smoke.judge_identity

-- Lattice and patch policy (paper/evaluation_feedback_lattice.md)
#print axioms FeedbackChannel.PatchDP.val_succ
#print axioms FeedbackChannel.PatchDP.val_eq_of_cert
#print axioms FeedbackChannel.PatchDP.val_one_le_finisher
#print axioms FeedbackChannel.PatchDP.le_val_one
#print axioms FeedbackChannel.PatchDP.theorem10
#print axioms FeedbackChannel.PatchDP.val_one_eq
#print axioms FeedbackChannel.PatchDP.stick_eq
#print axioms FeedbackChannel.PatchDP.theorem10_attained
#print axioms FeedbackChannel.PatchDP.one_hit_rate_witness
#print axioms FeedbackChannel.PatchDP.val_le_pval
#print axioms FeedbackChannel.PatchDP.val_single
#print axioms FeedbackChannel.PatchDP.lemma9
#print axioms FeedbackChannel.PatchStatic.prop3_hitProb
#print axioms FeedbackChannel.PatchStatic.prop3_expHits
#print axioms FeedbackChannel.PatchStatic.curve_single
#print axioms FeedbackChannel.PatchGreedy.prop3_greedy
#print axioms FeedbackChannel.PatchStatic.staticT_within
#print axioms FeedbackChannel.PatchStatic.staticT_skip
#print axioms FeedbackChannel.PatchStatic.prop4_staticT
#print axioms FeedbackChannel.PatchStatic.prop4_crossing
#print axioms FeedbackChannel.PatchStatic.prop4_gap
#print axioms FeedbackChannel.PatchStatic.prop4_one_category
#print axioms FeedbackChannel.PatchStatic.prop4_singletons
#print axioms FeedbackChannel.PatchStatic.static_not_monotone
#print axioms FeedbackChannel.PatchGreedy.curve_le_dual
#print axioms FeedbackChannel.PatchGreedy.curve_eq_dual
#print axioms FeedbackChannel.PatchGreedy.alloc_le_dual
#print axioms FeedbackChannel.PatchGreedy.curve_mono_refine
#print axioms FeedbackChannel.PatchGreedy.prop5
#print axioms FeedbackChannel.PatchWitness.prop7_note_values
#print axioms FeedbackChannel.PatchWitness.prop7_note_pair_insufficient
#print axioms FeedbackChannel.PatchWitness.prop7_own_counts
#print axioms FeedbackChannel.PatchWitness.prop7_own_counts_policy
#print axioms FeedbackChannel.PatchWitness.prop7_context_pair
#print axioms FeedbackChannel.PatchWitness.prop7_with_context
#print axioms FeedbackChannel.PatchWitness3.prop7_note_context_values
#print axioms FeedbackChannel.PatchWitness.prop8_witness
#print axioms FeedbackChannel.PatchWitness.greedy_not_optimal
#print axioms FeedbackChannel.LatticeJoin.acyclic_margins_zero
#print axioms FeedbackChannel.LatticeJoin.not_acyclic_witness
#print axioms FeedbackChannel.LatticeJoin.margins_determine_int_iff
#print axioms FeedbackChannel.LatticeJoin.margins_determine_iff_acyclic
#print axioms FeedbackChannel.LatticeJoin.cells_determine_margins
#print axioms FeedbackChannel.LatticeJoin.prop2c
#print axioms FeedbackChannel.LatticeJoin.prop2c_setoid
#print axioms FeedbackChannel.LatticeJoin.prop2c_four_cycle_witness
#print axioms FeedbackChannel.LatticeOrder.prop1_mono
#print axioms FeedbackChannel.LatticeOrder.prop1_converse
#print axioms FeedbackChannel.LatticeOrder.prop2
#print axioms FeedbackChannel.LatticeOrder.prop2_item_level

-- Training signal, judge measurement, gold calibration (paper/rl_training_signal_limits.md,
-- paper/judge_shared_error_measurement.md, paper/gold_calibration_second_grader.md)
#print axioms FeedbackChannel.Signal.Strategy.card_le_pow
#print axioms FeedbackChannel.Signal.ceil_log_div_le_of_le_pow
#print axioms FeedbackChannel.Signal.L1_card_le
#print axioms FeedbackChannel.Signal.L1_episodes
#print axioms FeedbackChannel.Signal.L1_example_outcome
#print axioms FeedbackChannel.Signal.L1_example_process
#print axioms FeedbackChannel.Signal.L1_incomparable
#print axioms FeedbackChannel.Signal.patchedScore_mem
#print axioms FeedbackChannel.Signal.L2_lower_bound
#print axioms FeedbackChannel.Signal.L2_qmin
#print axioms FeedbackChannel.Signal.L3_ceiling
#print axioms FeedbackChannel.Signal.L3_blind
#print axioms FeedbackChannel.Signal.L3_patch
#print axioms FeedbackChannel.Signal.L3_patch_share_of_failed
#print axioms FeedbackChannel.Signal.L3_patch_count
#print axioms FeedbackChannel.Signal.L3_blind_average
#print axioms FeedbackChannel.Signal.L3_fixture
#print axioms FeedbackChannel.Signal.L3_fixture_thresholds
#print axioms FeedbackChannel.Signal.L4_identity
#print axioms FeedbackChannel.Signal.L4_excess
#print axioms FeedbackChannel.Signal.L4_ceiling_iff
#print axioms FeedbackChannel.Signal.L4_cap
#print axioms FeedbackChannel.Signal.L4_reachable_iff
#print axioms FeedbackChannel.Signal.L4_observed_le
#print axioms FeedbackChannel.Signal.L4_fixture
#print axioms FeedbackChannel.Signal.L6_garbling
#print axioms FeedbackChannel.Signal.L6_garbling_stochastic
#print axioms FeedbackChannel.Judge.prop1_bookkeeping
#print axioms FeedbackChannel.Judge.model_params
#print axioms FeedbackChannel.Judge.prop2
#print axioms FeedbackChannel.Judge.prop2_inverse
#print axioms FeedbackChannel.Judge.gold_noise_excess
#print axioms FeedbackChannel.Judge.gold_noise_excess_rate
#print axioms FeedbackChannel.Judge.gold_noise_excess_pos
#print axioms FeedbackChannel.Judge.fixture
#print axioms FeedbackChannel.Raters.expect_prod_on
#print axioms FeedbackChannel.Raters.mass_one
#print axioms FeedbackChannel.Raters.prop1_walsh
#print axioms FeedbackChannel.Raters.kappa_eq
#print axioms FeedbackChannel.Raters.agree_eq
#print axioms FeedbackChannel.Raters.prop2_three_rater
#print axioms FeedbackChannel.Raters.prop2_gold
#print axioms FeedbackChannel.Raters.prop3_constraints
#print axioms FeedbackChannel.Raters.label_switch
#print axioms FeedbackChannel.Raters.pm_eq
#print axioms FeedbackChannel.Raters.p3_eq
#print axioms FeedbackChannel.Raters.prop4_cov
#print axioms FeedbackChannel.Raters.prop4_k3
#print axioms FeedbackChannel.Raters.prop4_R2
#print axioms FeedbackChannel.Raters.solve_rater
#print axioms FeedbackChannel.Raters.prop4_solution
#print axioms FeedbackChannel.Raters.asym_measured
#print axioms FeedbackChannel.Raters.asym_inversion
#print axioms FeedbackChannel.Raters.asym_delta_symm
#print axioms FeedbackChannel.Raters.mean_eq
#print axioms FeedbackChannel.Raters.prop5
#print axioms FeedbackChannel.Raters.mu_two
#print axioms FeedbackChannel.Raters.mu_three
#print axioms FeedbackChannel.Raters.mu_four
#print axioms FeedbackChannel.Raters.cmom_pair
#print axioms FeedbackChannel.Raters.cmom_triple
#print axioms FeedbackChannel.Raters.k1234_eq
#print axioms FeedbackChannel.Raters.six_equalities
#print axioms FeedbackChannel.Raters.meanCopy_0
#print axioms FeedbackChannel.Raters.meanCopy_1
#print axioms FeedbackChannel.Raters.meanCopy_2
#print axioms FeedbackChannel.Raters.meanCopy_3
#print axioms FeedbackChannel.Raters.massCopy
#print axioms FeedbackChannel.Raters.covCopy_raw
#print axioms FeedbackChannel.Raters.covCopy_eq
#print axioms FeedbackChannel.Raters.copy_grader_residual
#print axioms FeedbackChannel.Raters.copy_grader_detected
#print axioms FeedbackChannel.RatersJacobian.minor_eq
#print axioms FeedbackChannel.RatersJacobian.minor_det
#print axioms FeedbackChannel.RatersJacobian.jac_rank

-- Selection law and the multi-generation chain (paper/selection_law_kl_containment.md,
-- paper/evaluation_feedback_multigen.md)
#print axioms FeedbackChannel.MultigenRunningMax.chain_naive
#print axioms FeedbackChannel.MultigenRunningMax.naive_reported_eq_max
#print axioms FeedbackChannel.MultigenRunningMax.prob_all_le
#print axioms FeedbackChannel.MultigenRunningMax.prob_reported_le
#print axioms FeedbackChannel.MultigenRunningMax.expect_max
#print axioms FeedbackChannel.MultigenRunningMax.expect_reported
#print axioms FeedbackChannel.MultigenRunningMax.expect_reported_eq_expect_max
#print axioms FeedbackChannel.MultigenRunningMax.aSeq_mono
#print axioms FeedbackChannel.MultigenRunningMax.expect_reported_mono
#print axioms FeedbackChannel.MultigenRunningMax.aSeq_succ_sub
#print axioms FeedbackChannel.MultigenRunningMax.aSeq_increment_antitone
#print axioms FeedbackChannel.MultigenRunningMax.expect_reported_increment_antitone
#print axioms FeedbackChannel.MultigenRunningMax.prob_reported_eq_top
#print axioms FeedbackChannel.MultigenRunningMax.binomial_prob_reported_eq_top
#print axioms FeedbackChannel.MultigenRunningMax.tendsto_gap
#print axioms FeedbackChannel.MultigenRunningMax.chain_le_chain_naive
#print axioms FeedbackChannel.MultigenHoeffding.bernoulli_hoeffding
#print axioms FeedbackChannel.MultigenHoeffding.binomial_mgf
#print axioms FeedbackChannel.MultigenHoeffding.binomial_mgf_le
#print axioms FeedbackChannel.MultigenHoeffding.maximal_inequality
#print axioms FeedbackChannel.MultigenHoeffding.max_gap_le_hoeffding
#print axioms FeedbackChannel.MultigenHoeffding.prop5_hoeffding
#print axioms FeedbackChannel.MultigenGate.gapChange_eq
#print axioms FeedbackChannel.MultigenGate.naive_sub_gate
#print axioms FeedbackChannel.MultigenGate.naive_sub_gate_nonneg
#print axioms FeedbackChannel.MultigenGate.naive_sub_gate_nonpos
#print axioms FeedbackChannel.MultigenGate.naive_sub_gate_eq_zero
#print axioms FeedbackChannel.MultigenGate.sign_undetermined
#print axioms FeedbackChannel.MultigenMixed.kernel_sub_u
#print axioms FeedbackChannel.MultigenMixed.s_succ
#print axioms FeedbackChannel.MultigenMixed.window_recursion
#print axioms FeedbackChannel.MultigenMixed.E_nonneg
#print axioms FeedbackChannel.MultigenMixed.full_window_nonneg_of_landing
#print axioms FeedbackChannel.MultigenMixed.full_window_nonneg
#print axioms FeedbackChannel.MultigenMixed.L1
#print axioms FeedbackChannel.MultigenMixed.distance_two_closure
#print axioms FeedbackChannel.MultigenMixed.distance_two_nonneg
#print axioms FeedbackChannel.MultigenMixed.gated_le_naive_near_target
#print axioms FeedbackChannel.MultigenCountDominance.L1
#print axioms FeedbackChannel.MultigenCountDominance.L2
#print axioms FeedbackChannel.MultigenCountDominance.L3
#print axioms FeedbackChannel.MultigenCountDominance.L4
#print axioms FeedbackChannel.MultigenCountDominance.one_gated_step_le
#print axioms FeedbackChannel.MultigenCountDominance.gated_hit_le
#print axioms FeedbackChannel.MultigenCountDominance.gated_expect_le
#print axioms FeedbackChannel.SelectionKTwo.M2_eq_half_meanAbsDev
#print axioms FeedbackChannel.SelectionKTwo.sum_choose_abs
#print axioms FeedbackChannel.SelectionKTwo.meanAbsDev_eq
#print axioms FeedbackChannel.SelectionKTwo.aSq_eq
#print axioms FeedbackChannel.SelectionKTwo.aSq_succ_div
#print axioms FeedbackChannel.SelectionKTwo.step_ratio_eq
#print axioms FeedbackChannel.SelectionKTwo.step_ratio_gt_one
#print axioms FeedbackChannel.SelectionKTwo.a_strictMonoOn
#print axioms FeedbackChannel.SelectionKTwo.aSq_eq_wallis
#print axioms FeedbackChannel.SelectionKTwo.tendsto_aSq
#print axioms FeedbackChannel.SelectionKTwo.tendsto_a
#print axioms FeedbackChannel.SelectionKTwo.r_strictMonoOn
#print axioms FeedbackChannel.SelectionKTwo.tendsto_r
#print axioms FeedbackChannel.SelectionKTwo.r_lt_lim
#print axioms FeedbackChannel.SelectionContainment.atom_le
#print axioms FeedbackChannel.SelectionContainment.atom_lt
#print axioms FeedbackChannel.SelectionContainment.telescope
#print axioms FeedbackChannel.SelectionContainment.kl_scores_le
#print axioms FeedbackChannel.SelectionContainment.kl_scores_lt
#print axioms FeedbackChannel.SelectionContainment.kl_record_eq_kl_scores
#print axioms FeedbackChannel.SelectionContainment.theoremB
#print axioms FeedbackChannel.SelectionContainment.theoremB_strict
#print axioms FeedbackChannel.SelectionContainment.theoremB_eq_iff
#print axioms FeedbackChannel.SelectionContainment.hasDerivAt_G
#print axioms FeedbackChannel.SelectionContainment.G_one
#print axioms FeedbackChannel.SelectionTieRules.prob_max_score_eq
#print axioms FeedbackChannel.SelectionTieRules.swap_sum
#print axioms FeedbackChannel.SelectionTieRules.keptLaw_eq
#print axioms FeedbackChannel.SelectionTieRules.theoremB_every_tie_rule
#print axioms FeedbackChannel.SelectionTieRules.theoremB_every_tie_rule_eq_iff
#print axioms FeedbackChannel.SelectionTieFree.tieFree_integral

-- Restricted FRC adaptive equality-query coupling, HRC-FRC-02
#print axioms FeedbackChannel.FRC.noHitPath_length
#print axioms FeedbackChannel.FRC.run_trigger_eq_clean_of_not_mem
#print axioms FeedbackChannel.FRC.changedTriggers_card_le
#print axioms FeedbackChannel.FRC.rejectedTriggers_card_le
#print axioms FeedbackChannel.FRC.randomized_rejection_bound
#print axioms FeedbackChannel.FRC.randomized_audit_floor
#print axioms FeedbackChannel.FRC.rejectedTriggers_card_le_sharp
#print axioms FeedbackChannel.FRC.randomized_rejection_bound_sharp
-- Recursive spectral improvement (lean/FeedbackChannel/RSISpectralThreshold.lean)
#print axioms FeedbackChannel.RSISpectralThreshold.dominant_gt_one_iff
#print axioms FeedbackChannel.RSISpectralThreshold.budget_balance
#print axioms FeedbackChannel.RSISpectralThreshold.budget_balance_attained

-- CPF-01: sharp joint false-acceptance interval and audit contraction
#print axioms FeedbackChannel.CPF.frechet
#print axioms FeedbackChannel.CPF.witness
#print axioms FeedbackChannel.CPF.atom_total
#print axioms FeedbackChannel.CPF.conditional_audit
-- CPF-01 §2: adaptive certified-rejection audit (CPFAudit.lean)
#print axioms FeedbackChannel.CPFAudit.Model.value_le_mass
#print axioms FeedbackChannel.CPFAudit.Model.value_le_residual
#print axioms FeedbackChannel.CPFAudit.Model.exists_optimal
#print axioms FeedbackChannel.CPFAudit.Model.residual_fixed
#print axioms FeedbackChannel.CPFAudit.Model.valid_fixed
#print axioms FeedbackChannel.CPFAudit.Model.value_le_fixed
#print axioms FeedbackChannel.CPFAudit.witness_adaptive
#print axioms FeedbackChannel.CPFAudit.witness_fixed
#print axioms FeedbackChannel.CPFAudit.witness_lower

-- CPF-02: statement-level circuit bridges (CPF02/Canonical.lean)
#print axioms FeedbackChannel.CPF02.openai_exact_iff
#print axioms FeedbackChannel.CPF02.anthropic_exact_to_canonical
#print axioms FeedbackChannel.CPF02.anthropic_approx_to_canonical
#print axioms FeedbackChannel.CPF02.lower_transfer

-- CPF-02: reverse compiler, bound normalization, VP/VNP transports (CPF02/Bridges.lean)
#print axioms FeedbackChannel.CPF02.computes_mono
#print axioms FeedbackChannel.CPF02.statement_computes_mono
#print axioms FeedbackChannel.CPF02.canonical_to_anthropic
#print axioms FeedbackChannel.CPF02.charged_free_sandwich
#print axioms FeedbackChannel.CPF02.lower_transfer_reverse
#print axioms FeedbackChannel.CPF02.polyBounded_mono
#print axioms FeedbackChannel.CPF02.allIndex_mono
#print axioms FeedbackChannel.CPF02.polyBounded_iff_allIndex
#print axioms FeedbackChannel.CPF02.openai_vp_iff
#print axioms FeedbackChannel.CPF02.vp_iff_anthropic
#print axioms FeedbackChannel.CPF02.computes_rename
#print axioms FeedbackChannel.CPF02.witness_sum_reindex
#print axioms FeedbackChannel.CPF02.openai_vnp_iff_canonical
#print axioms FeedbackChannel.CPF02.vp_subset_vnp
#print axioms FeedbackChannel.CPF02.aeval_bool_eq
#print axioms FeedbackChannel.CPF02.canonical_vnp_to_anthropic
#print axioms FeedbackChannel.CPF02.totalDegree_eval₂Hom_le
#print axioms FeedbackChannel.CPF02.anthropic_vnp_to_canonical
#print axioms FeedbackChannel.CPF02.vnp_iff_anthropic
#print axioms FeedbackChannel.CPF02.computes_map
#print axioms FeedbackChannel.CPF02.statement_computes_map
#print axioms FeedbackChannel.CPF02.laurent_const_coeff
#print axioms FeedbackChannel.CPF02.computes_approximates
#print axioms FeedbackChannel.CPF02.statement_computes_approximates
#print axioms FeedbackChannel.CPF02.vp_subset_vpbar
#print axioms FeedbackChannel.CPF02.statement_vp_subset_vpbar

-- CPF-03: semantic mutation witnesses
#print axioms FeedbackChannel.CPF03.approximate_bound_transfer
#print axioms FeedbackChannel.CPF03.no_reverse_bound
#print axioms FeedbackChannel.CPF03.pointwise_threshold
#print axioms FeedbackChannel.CPF03.no_uniform_threshold

-- CFH-07: partial mathematical evidence
#print axioms FeedbackChannel.CFH07.sparse_sum
#print axioms FeedbackChannel.CFH07.restrict_subset
#print axioms FeedbackChannel.CFH07.restrict_retains
#print axioms FeedbackChannel.CFH07.replay_retains
#print axioms FeedbackChannel.CFH07.replay_subset
#print axioms FeedbackChannel.CFH07.singleton_identification

-- CFH-16 abstract budget and checkpoint invariants
#print axioms FeedbackChannel.CFH16.charge_preserves
#print axioms FeedbackChannel.CFH16.charge_reject
#print axioms FeedbackChannel.CFH16.merge_sound
#print axioms FeedbackChannel.CFH16.merge_preserves
#print axioms FeedbackChannel.CFH16.checkpoint_safe
#print axioms FeedbackChannel.CFH16.interrupt_safe
#print axioms FeedbackChannel.CFH16.observation_safe

-- EM-MPT supporting lemmas (candidate until CI passes)
#print axioms FeedbackChannel.MathReasoningBounds.oneSlackExchange
#print axioms FeedbackChannel.MathReasoningBounds.oneSlackMonotone
#print axioms FeedbackChannel.MathReasoningBounds.pairDenomDelta
#print axioms FeedbackChannel.MathReasoningBounds.equalLossWitness
#print axioms FeedbackChannel.MathReasoningBounds.affineEndpoints
#print axioms FeedbackChannel.MathReasoningBounds.gapTelescopes

-- PDI-01 algebraic targets
#print axioms FeedbackChannel.ProofDependency.shared_floor
#print axioms FeedbackChannel.ProofDependency.shared_two_gap
#print axioms FeedbackChannel.ProofDependency.shared_two_dominates
#print axioms FeedbackChannel.ProofDependency.two_event_bounds

-- PDI-07 risk targets (pending CI)
#print axioms FeedbackChannel.ProofDependencyRisk.conditional_hazard_floor
#print axioms FeedbackChannel.ProofDependencyRisk.conditional_hazard_cap
#print axioms FeedbackChannel.ProofDependencyRisk.spending_cap
#print axioms FeedbackChannel.ProofDependencyRisk.exposure_cap
#print axioms FeedbackChannel.ProofDependencyRisk.charge_bound
#print axioms FeedbackChannel.ProofDependencyRisk.robust_two_upper
#print axioms FeedbackChannel.ProofDependencyRisk.robust_two_attained

-- CLQ draft arithmetic gates (verification pending)
#print axioms FeedbackChannel.CollatzQuotient.oddNumerator_four
#print axioms FeedbackChannel.CollatzQuotient.odd_bound
#print axioms FeedbackChannel.CollatzQuotient.strict_descent
#print axioms FeedbackChannel.CollatzQuotient.closed_region
#print axioms FeedbackChannel.CollatzQuotient.finite_entry
#print axioms FeedbackChannel.CollatzQuotient.gate_range
#print axioms FeedbackChannel.CollatzQuotient.gate_unique

-- ZKL-20: bulk lifting and context lookup (unbounded syntax)
#print axioms FeedbackChannel.CertificateLift.lift_add
#print axioms FeedbackChannel.CertificateLift.lookup_bulk

-- ZKL-21: structural raw lookup jumps
#print axioms FeedbackChannel.CertificateLift.rawLookup_drop
#print axioms FeedbackChannel.CertificateLift.rawLookup_jump

-- NFAS: supporting algebra for the two-action identity and three-world ceilings
#print axioms FeedbackChannel.NFAS.three_conflict_ceiling
#print axioms FeedbackChannel.NFAS.three_binary_ceiling
#print axioms FeedbackChannel.NFAS.two_action_threshold

-- MIT-01 supporting lemma (local kernel rebuild 2026-11-25)
#print axioms InstrumentTransfer.paid_gain_iff

-- MIT-09/10 supporting lemmas
#print axioms CertifiedPrecision.lrr_entry_close
#print axioms CertifiedPrecision.tv_box_bound
#print axioms CertifiedPrecision.ratio_box_mono
#print axioms CertifiedPrecision.robust_dominance
#print axioms CertifiedPrecision.approx_argmax_regret
#print axioms CertifiedPrecision.path_bound_step

-- TFAF independent semantic witnesses (research/theorem_fidelity/)
#print axioms FeedbackChannel.TheoremFidelity.tf01_exists_bad_not_all_bad
#print axioms FeedbackChannel.TheoremFidelity.tf02_universal_not_function
#print axioms FeedbackChannel.TheoremFidelity.tf03_cycle_optimum_three
#print axioms FeedbackChannel.TheoremFidelity.tf04_unsat_three_cnf
#print axioms FeedbackChannel.TheoremFidelity.tf05_exponential_alphabet_unbounded
#print axioms FeedbackChannel.TheoremFidelity.tf06_exponential_construction_example

-- CCF: certificate interface and finite risk core
#print axioms CertificateContext.exact_iff_separates
#print axioms CertificateContext.policy_le_upper
#print axioms CertificateContext.policy_attains_upper
#print axioms CertificateContext.cell_mixture_upper
#print axioms CertificateContext.finite_mixture_upper
#print axioms CertificateContext.union_indicator_le_sum
#print axioms CertificateContext.missingness_bounds

-- RH-PL-17: native recurrence curriculum
#print axioms FeedbackChannel.RHCompactification.extend_at_new
#print axioms FeedbackChannel.RHCompactification.extend_before
#print axioms FeedbackChannel.RHCompactification.prefix_zero
#print axioms FeedbackChannel.RHCompactification.prefix_restrict
#print axioms FeedbackChannel.RHCompactification.prefix_extend
#print axioms FeedbackChannel.RHCompactification.prefix_agreement
#print axioms FeedbackChannel.RHCompactification.orbit_isPrefix
#print axioms FeedbackChannel.RHCompactification.prefix_eq_orbit
#print axioms FeedbackChannel.RHCompactification.prefix_exists
#print axioms FeedbackChannel.RHCompactification.prefix_graph_domain
#print axioms FeedbackChannel.RHCompactification.prefix_graph_functional
#print axioms FeedbackChannel.RHCompactification.prefix_graph_overlap
#print axioms FeedbackChannel.RHCompactification.glue_agrees
#print axioms FeedbackChannel.RHCompactification.glued_graph_iff
#print axioms FeedbackChannel.RHCompactification.glue_zero
#print axioms FeedbackChannel.RHCompactification.glue_succ
#print axioms FeedbackChannel.RHCompactification.orbit_recurrence
#print axioms FeedbackChannel.RHCompactification.recurrence_unique
#print axioms FeedbackChannel.RHCompactification.recurrence_exists_unique
#print axioms FeedbackChannel.RHCompactification.glue_eq_orbit
#print axioms FeedbackChannel.RHCompactification.denominator_zero
#print axioms FeedbackChannel.RHCompactification.denominator_succ
#print axioms FeedbackChannel.RHCompactification.denominator_unique
#print axioms FeedbackChannel.RHCompactification.denominator_step_to_exact
#print axioms FeedbackChannel.RHCompactification.denominator_exact_to_step
#print axioms FeedbackChannel.RHCompactification.denominator_step_equiv
#print axioms FeedbackChannel.RHCompactification.denominator_exact
#print axioms FeedbackChannel.RHCompactification.denominator_exact_unique
#print axioms FeedbackChannel.RHCompactification.joint_zero
#print axioms FeedbackChannel.RHCompactification.joint_succ
#print axioms FeedbackChannel.RHCompactification.joint_denominator
#print axioms FeedbackChannel.RHCompactification.numerator_succ
#print axioms FeedbackChannel.RHCompactification.joint_unique
#print axioms FeedbackChannel.RHCompactification.joint_components_unique
#print axioms FeedbackChannel.RHCompactification.witness_denominator_six
#print axioms FeedbackChannel.RHCompactification.witness_joint_six

-- RH-PL-18: relational affine numerator step
#print axioms FeedbackChannel.RHNumeratorStep.affine_step_zero_iff
#print axioms FeedbackChannel.RHNumeratorStep.affine_step_succ_iff
#print axioms FeedbackChannel.RHNumeratorStep.affine_step_iff_graph
#print axioms FeedbackChannel.RHNumeratorStep.affine_step_total
#print axioms FeedbackChannel.RHNumeratorStep.affine_step_functional
#print axioms FeedbackChannel.RHNumeratorStep.affine_recurrence_iff
#print axioms FeedbackChannel.RHNumeratorStep.affine_recurrence_exists_unique
#print axioms FeedbackChannel.RHNumeratorStep.affine_recurrence_eq_joint_numerator

-- RHT-27/28: declared feedback factorization and affine composition
#print axioms FeedbackChannel.TrainingParanoia.fibreConstant_iff_factors
#print axioms FeedbackChannel.TrainingParanoia.fibreConstant_postprocess
#print axioms FeedbackChannel.TrainingParanoia.identity_feedback_vacuous
#print axioms FeedbackChannel.TrainingParanoia.unsafe_permitted_feedback
#print axioms FeedbackChannel.TrainingParanoia.budget_eq_weighted
#print axioms FeedbackChannel.TrainingParanoia.budget_mono
#print axioms FeedbackChannel.TrainingParanoia.chain_le_budget
#print axioms FeedbackChannel.TrainingParanoia.chain_le_weighted
#print axioms FeedbackChannel.TrainingParanoia.chain_le_clipped

-- SBC-01: semantic boundary calculus and filtration efficacy
#print axioms FeedbackChannel.SemanticBoundary.conditional_tag_enforcement_pointwise
#print axioms FeedbackChannel.SemanticBoundary.conditional_tag_enforcement
#print axioms FeedbackChannel.SemanticBoundary.tag_only_fa_le_mismatch
#print axioms FeedbackChannel.SemanticBoundary.no_bound_without_tag_validity
#print axioms FeedbackChannel.SemanticBoundary.redteam_mismatch_witness
#print axioms FeedbackChannel.SemanticBoundary.fa_implies_three_defects
#print axioms FeedbackChannel.SemanticBoundary.end_to_end_fa_bound
#print axioms FeedbackChannel.SemanticBoundary.end_to_end_fa_bound_sharp
#print axioms FeedbackChannel.SemanticBoundary.premise_drop_defeats_bound
#print axioms FeedbackChannel.SemanticBoundary.mam_hard_gate_non_compensatory
#print axioms FeedbackChannel.SemanticBoundary.linear_scalarization_defeated
#print axioms FeedbackChannel.SemanticBoundary.linear_scalarization_rational_witness
#print axioms FeedbackChannel.SemanticBoundary.filtration_retraining_bound
#print axioms FeedbackChannel.SemanticBoundary.actor_retraining_coverage_lift
#print axioms FeedbackChannel.SemanticBoundary.evasion_shift_counterexample
