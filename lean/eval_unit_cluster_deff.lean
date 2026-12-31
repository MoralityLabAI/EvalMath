import Mathlib.Tactic
import Mathlib.Probability.Moments.Covariance
import Mathlib.Probability.Moments.Variance
open Finset
namespace EvalUnitClusterDeff

theorem var_sum_pairwise {α : Type*} [Fintype α] [DecidableEq α] {Ω : Type*} [MeasurableSpace Ω]
    (μ : MeasureTheory.Measure Ω) (hμ : MeasureTheory.IsProbabilityMeasure μ) (X : α → Ω → ℝ)
    (h : ∀ i, MeasureTheory.MemLp (X i) 2 μ)
    (hSm : AEMeasurable (∑ i, X i) μ) :
    ProbabilityTheory.variance (∑ i, X i) μ
      = ∑ i, ∑ j, ProbabilityTheory.covariance (X i) (X j) μ := by
  have hS : MeasureTheory.MemLp (∑ i, X i) 2 μ :=
    MeasureTheory.memLp_finsetSum' univ (fun i _ => h i)
  rw [← ProbabilityTheory.covariance_self hSm]
  rw [ProbabilityTheory.covariance_sum_left h hS]
  refine Finset.sum_congr rfl fun i _ => ?_
  rw [ProbabilityTheory.covariance_sum_right h (h i)]

theorem var_within_game {ι : Type*} [Fintype ι] [DecidableEq ι] {m : ℕ} {Ω : Type*} [MeasurableSpace Ω]
    (μ : MeasureTheory.Measure Ω) (hμ : MeasureTheory.IsProbabilityMeasure μ) {g : ι}
    (X : ι × Fin m → Ω → ℝ) (s d : ℝ) (hm : m ≠ 0)
    (h : ∀ p, MeasureTheory.MemLp (X p) 2 μ) (hmeas : ∀ p, AEMeasurable (X p) μ)
    (hSmeas : AEMeasurable (∑ i : Fin m, X (g, i)) μ)
    (hvar : ∀ i, ProbabilityTheory.variance (X (g, i)) μ = s)
    (hcov : ∀ i j, i ≠ j → ProbabilityTheory.covariance (X (g, i)) (X (g, j)) μ = d) :
    ProbabilityTheory.variance (∑ i : Fin m, X (g, i)) μ = m * s + (m * (m - 1)) * d := by
  rw [var_sum_pairwise μ hμ (fun i => X (g, i)) (fun i => h (g, i)) hSmeas]
  have hdiag : ∀ i, ProbabilityTheory.covariance (X (g, i)) (X (g, i)) μ = s := fun i => by
    rw [← hvar i, ProbabilityTheory.covariance_self (hmeas (g, i))]
  have key : ∀ i : Fin m, ∑ j : Fin m, ProbabilityTheory.covariance (X (g, i)) (X (g, j)) μ
      = s + (m - 1) * d := by
    intro i
    have hsplit : (univ : Finset (Fin m)) = insert i (univ.erase i) :=
      (Finset.insert_erase (mem_univ i)).symm
    rw [hsplit, Finset.sum_insert (by simp)]
    rw [hdiag i]
    have hje : ∀ j ∈ univ.erase i, ProbabilityTheory.covariance (X (g, i)) (X (g, j)) μ = d :=
      fun j hj => hcov i j (Ne.symm (Finset.mem_erase.mp hj).1)
    rw [Finset.sum_congr rfl hje, Finset.sum_const, ← one_mul d, ← smul_mul_assoc,
      Nat.smul_one_eq_cast]
    simp only [Finset.card_erase_of_mem (mem_univ i), Finset.card_univ, Fintype.card_fin]
    have h1 : 1 ≤ m := by omega
    rw [Nat.cast_sub h1, one_mul]
    ring
  rw [Finset.sum_congr rfl (fun i _ => key i)]
  simp [Finset.sum_const]
  push_cast
  ring


theorem variance_div_const {Ω : Type*} [MeasurableSpace Ω]
    (μ : MeasureTheory.Measure Ω) (hμ : MeasureTheory.IsProbabilityMeasure μ) (S : Ω → ℝ) (c : ℝ)
    (hmeasS : AEMeasurable S μ) (hmeas2 : AEMeasurable (fun ω => c⁻¹ * S ω) μ) :
    ProbabilityTheory.variance (fun ω => S ω / c) μ = ProbabilityTheory.variance S μ / c ^ 2 := by
  have hconv : (fun ω => S ω / c) = fun ω => c⁻¹ * S ω := by funext ω; rw [div_eq_inv_mul]
  rw [hconv, ← ProbabilityTheory.covariance_self hmeas2]
  simp_rw [ProbabilityTheory.covariance_const_mul_left, ProbabilityTheory.covariance_const_mul_right,
    ProbabilityTheory.covariance_self hmeasS]
  field_simp


theorem nat_smul_eq_cast (n : ℕ) (x : ℝ) : n • x = (n:ℝ) * x := by
  rw [← one_mul x, ← smul_mul_assoc, Nat.smul_one_eq_cast]
  ring

theorem cluster_deff {ι : Type*} [Fintype ι] [DecidableEq ι] {m : ℕ} {Ω : Type*} [MeasurableSpace Ω]
    (μ : MeasureTheory.Measure Ω) (hμ : MeasureTheory.IsProbabilityMeasure μ)
    (X : ι × Fin m → Ω → ℝ) (sigma rho : ℝ) (hG : 0 < Fintype.card ι) (hm : m ≠ 0)
    (h : ∀ p, MeasureTheory.MemLp (X p) 2 μ) (hmeas : ∀ p, AEMeasurable (X p) μ)
    (hSmSg : ∀ g, AEMeasurable (∑ i : Fin m, X (g, i)) μ)
    (hSmS : AEMeasurable (∑ g : ι, ∑ i : Fin m, X (g, i)) μ)
    (hmeanmeas : AEMeasurable (fun ω => (∑ g : ι, ∑ i : Fin m, X (g, i) ω) / ((Fintype.card ι * m : ℕ):ℝ)) μ)
    (hvar : ∀ p, ProbabilityTheory.variance (X p) μ = sigma ^ 2)
    (hcov : ∀ g i j, i ≠ j → ProbabilityTheory.covariance (X (g, i)) (X (g, j)) μ = rho * sigma ^ 2)
    (hcross : ∀ g h i j, g ≠ h → ProbabilityTheory.covariance (X (g, i)) (X (h, j)) μ = 0) :
    ProbabilityTheory.variance (fun ω => (∑ g : ι, ∑ i : Fin m, X (g, i) ω) / ((Fintype.card ι * m : ℕ):ℝ)) μ
      = sigma ^ 2 / ((Fintype.card ι * m : ℕ):ℝ) * (1 + ((((Fintype.card ι * m : ℕ):ℝ) / ((Fintype.card ι:ℝ)) - 1) * rho)) := by
  classical
  have hSgmem : ∀ g, MeasureTheory.MemLp (∑ i : Fin m, X (g, i)) 2 μ := fun g =>
    MeasureTheory.memLp_finsetSum' univ (fun i _ => h (g, i))
  have hSmemS : MeasureTheory.MemLp (∑ g : ι, ∑ i : Fin m, X (g, i)) 2 μ :=
    MeasureTheory.memLp_finsetSum' univ (fun g _ => hSgmem g)
  have hcovpair : ∀ g hh, ProbabilityTheory.covariance (∑ i : Fin m, X (g, i))
        (∑ j : Fin m, X (hh, j)) μ
      = ∑ i, ∑ j, ProbabilityTheory.covariance (X (g, i)) (X (hh, j)) μ := by
    intro g hh
    rw [ProbabilityTheory.covariance_sum_left (fun i => h (g, i)) (hSgmem hh)]
    refine Finset.sum_congr rfl fun i _ => ?_
    rw [ProbabilityTheory.covariance_sum_right (fun j => h (hh, j)) (h (g, i))]
  have hvalg : ∀ g, ProbabilityTheory.variance (∑ i : Fin m, X (g, i)) μ
      = m * sigma ^ 2 + (m * (m - 1)) * (rho * sigma ^ 2) := fun g =>
    var_within_game (g := g) μ hμ X (sigma ^ 2) (rho * sigma ^ 2) hm
      (fun p => h p) hmeas (hSmSg g) (fun i => hvar (g, i)) (fun i j hij => hcov g i j hij)
  have hvarS : ProbabilityTheory.variance (∑ g : ι, ∑ i : Fin m, X (g, i)) μ
      = ∑ g, ∑ hh, ProbabilityTheory.covariance (∑ i : Fin m, X (g, i))
          (∑ j : Fin m, X (hh, j)) μ :=
    var_sum_pairwise μ hμ (fun g => ∑ i : Fin m, X (g, i)) hSgmem hSmS

  have hsplit : ∀ g, ∑ hh : ι, ProbabilityTheory.covariance (∑ i : Fin m, X (g, i))
        (∑ j : Fin m, X (hh, j)) μ
      = m * sigma ^ 2 + (m * (m - 1)) * (rho * sigma ^ 2) := by
    intro g
    have hins : (univ : Finset ι) = insert g (univ.erase g) :=
      (Finset.insert_erase (mem_univ g)).symm
    rw [hins, Finset.sum_insert (by simp)]
    rw [ProbabilityTheory.covariance_self (hSmSg g), hvalg g]
    have hzero : ∀ hh ∈ univ.erase g, ProbabilityTheory.covariance (∑ i : Fin m, X (g, i))
        (∑ j : Fin m, X (hh, j)) μ = 0 := by
      intro hh hmem
      rw [hcovpair g hh]
      apply Finset.sum_eq_zero
      intro i _
      rw [Finset.sum_eq_zero]
      intro j _
      exact hcross g hh i j (Ne.symm (Finset.mem_erase.mp hmem).1)
    rw [Finset.sum_congr rfl hzero, Finset.sum_const_zero]
    ring

  have hmpos : 0 < m := by omega
  have hnpos : 0 < Fintype.card ι * m := Nat.mul_pos hG hmpos
  have hpoint : ∀ ω, (∑ g : ι, ∑ i : Fin m, X (g, i)) ω = ∑ g : ι, ∑ i : Fin m, X (g, i) ω :=
    fun ω => by simp
  have hmeanform : (fun ω => (∑ g : ι, ∑ i : Fin m, X (g, i) ω) / ((Fintype.card ι * m : ℕ):ℝ))
      = fun ω => ((∑ g : ι, ∑ i : Fin m, X (g, i)) ω) / ((Fintype.card ι * m : ℕ):ℝ) := by
    funext ω
    rw [hpoint ω]
  have hmeas2 : AEMeasurable (fun ω => (((Fintype.card ι * m : ℕ):ℝ)⁻¹ * (∑ g : ι, ∑ i : Fin m, X (g, i)) ω)) μ := by
    have heq : (fun ω => (((Fintype.card ι * m : ℕ):ℝ)⁻¹ * (∑ g : ι, ∑ i : Fin m, X (g, i)) ω))
        = fun ω => ((∑ g : ι, ∑ i : Fin m, X (g, i)) ω) / ((Fintype.card ι * m : ℕ):ℝ) :=
      funext fun ω => (div_eq_inv_mul _ _).symm
    rw [heq]
    have heq2 : (fun ω => ((∑ g : ι, ∑ i : Fin m, X (g, i)) ω) / ((Fintype.card ι * m : ℕ):ℝ))
        = fun ω => (∑ g : ι, ∑ i : Fin m, X (g, i) ω) / ((Fintype.card ι * m : ℕ):ℝ) :=
      funext fun ω => by rw [hpoint ω]
    rw [heq2]
    exact hmeanmeas
  rw [hmeanform]
  have hvd := variance_div_const μ hμ (∑ g : ι, ∑ i : Fin m, X (g, i)) ((Fintype.card ι * m : ℕ):ℝ) hSmS hmeas2
  rw [hvd]
  rw [hvarS, Finset.sum_congr rfl (fun g _ => hsplit g)]
  simp only [Finset.sum_add_distrib, Finset.sum_const, Finset.card_univ, Fintype.card_fin]
  simp_rw [nat_smul_eq_cast]
  have hGpos : (0:ℝ) < (Fintype.card ι:ℝ) := by exact_mod_cast hG
  have hmposR : (0:ℝ) < (m:ℝ) := by exact_mod_cast hmpos
  have hnposR : (0:ℝ) < ((Fintype.card ι * m : ℕ):ℝ) := by exact_mod_cast hnpos
  have hdeff : ((Fintype.card ι * m : ℕ):ℝ) / ((Fintype.card ι:ℝ)) = (m:ℝ) := by
    field_simp [hGpos]
    push_cast
    ring
  rw [hdeff]
  push_cast
  field_simp [hGpos, hmposR]
  try ring_nf


section Bootstrap

variable {G : ℕ}

noncomputable def bootE (G : ℕ) (f : (Fin G → Fin G) → ℝ) : ℝ := (∑ D : Fin G → Fin G, f D) / ((G:ℝ) ^ G)

theorem bootE_const {G : ℕ} (hG : 0 < G) (c : ℝ) : bootE G (fun _ => c) = c := by
  simp only [bootE]
  rw [Finset.sum_const, ← one_mul c, ← smul_mul_assoc, Nat.smul_one_eq_cast]
  simp


theorem draw_marginal {G : ℕ} (d : Fin G) (f : Fin G → ℝ) :
    ∑ D : Fin G → Fin G, f (D d) = (G:ℝ) ^ (G - 1) * ∑ g, f g := by
  have h := Fintype.sum_piFinset_apply (ι := Fin G) (κ := Fin G) (f := f) (s := (univ : Finset (Fin G))) (i := d)
  simp only [Fintype.piFinset_univ, Finset.card_univ, Fintype.card_fin] at h
  rw [nat_smul_eq_cast, Nat.cast_pow] at h
  exact h


theorem bootE_draw {G : ℕ} (hG : 0 < G) (d : Fin G) (f : Fin G → ℝ) :
    bootE G (fun D => f (D d)) = (∑ g, f g) / (G:ℝ) := by
  simp only [bootE]
  rw [draw_marginal d f]
  have hG1 : G - 1 + 1 = G := by omega
  have hsplit : ((G:ℝ) ^ G) = ((G:ℝ) ^ (G - 1)) * (G:ℝ) := by
    rw [← Nat.succ_pred_eq_of_pos hG, pow_succ]
    simp
  rw [hsplit]
  field_simp


theorem bootE_add {G : ℕ} (f g : (Fin G → Fin G) → ℝ) :
    bootE G (fun D => f D + g D) = bootE G f + bootE G g := by
  simp only [bootE, Finset.sum_add_distrib, add_div]

theorem bootE_smul {G : ℕ} (c : ℝ) (f : (Fin G → Fin G) → ℝ) :
    bootE G (fun D => c * f D) = c * bootE G f := by
  simp only [bootE]
  rw [← Finset.mul_sum univ f c, mul_div_assoc]

theorem bootE_sum_swap {G : ℕ} {κ : Type*} [Fintype κ] (f : κ → (Fin G → Fin G) → ℝ) :
    bootE G (fun D => ∑ k, f k D) = ∑ k, bootE G (fun D => f k D) := by
  simp only [bootE]
  rw [Finset.sum_comm, Finset.sum_div]


theorem bootstrap_totals_exact {G : ℕ} (hG : 0 < G) (T : Fin G → ℝ) :
    bootE G (fun D => ∑ d : Fin G, T (D d)) = ∑ g, T g := by
  rw [bootE_sum_swap (fun d D => T (D d))]
  simp only [bootE_draw hG]
  simp only [Finset.sum_const, nat_smul_eq_cast, Finset.card_univ, Fintype.card_fin]
  field_simp


theorem bootstrap_ratio_exact {G : ℕ} (hG : 0 < G) (a b : Fin G → ℝ) (hb : ∀ g, 0 < b g) :
    bootE G (fun D => (∑ d, a (D d)) / (∑ d, b (D d)))
      = ((∑ g, a g) / (∑ g, b g))
        + bootE G (fun D => ((∑ g, b g) * ∑ d, a (D d) - (∑ g, a g) * ∑ d, b (D d))
            / ((∑ g, b g) * ∑ d, b (D d))) := by
  have hpt : ∀ D : Fin G → Fin G, (∑ d, a (D d)) / (∑ d, b (D d))
      = ((∑ g, a g) / (∑ g, b g))
        + ((∑ g, b g) * ∑ d, a (D d) - (∑ g, a g) * ∑ d, b (D d))
            / ((∑ g, b g) * ∑ d, b (D d)) := by
    intro D
    have hSb : 0 < ∑ d, b (D d) := by
      apply Finset.sum_pos (fun d _ => hb (D d))
      exact ⟨⟨0, hG⟩, mem_univ _⟩
    have hB : 0 < ∑ g, b g := by
      apply Finset.sum_pos (fun g _ => hb g)
      exact ⟨⟨0, hG⟩, mem_univ _⟩
    field_simp
    try ring
  have h1 : bootE G (fun D => (∑ d, a (D d)) / (∑ d, b (D d)))
      = bootE G (fun D => ((∑ g, a g) / (∑ g, b g))
        + ((∑ g, b g) * ∑ d, a (D d) - (∑ g, a g) * ∑ d, b (D d))
            / ((∑ g, b g) * ∑ d, b (D d))) := by
    simp only [bootE]
    rw [Finset.sum_congr rfl (fun D _ => hpt D)]
  rw [h1, bootE_add, bootE_const hG]


theorem bootE_congr {G : ℕ} {f g : (Fin G → Fin G) → ℝ} (h : ∀ D, f D = g D) :
    bootE G f = bootE G g := by
  simp only [bootE]
  rw [Finset.sum_congr rfl (fun D _ => h D)]

set_option maxRecDepth 10000 in
theorem bootstrap_first_order {G : ℕ} (hG : 0 < G) (a b : Fin G → ℝ) (hb : ∀ g, 0 < b g)
    (hUV : bootE G (fun D => ((∑ d, a (D d)) - (∑ g, a g)) * ((∑ d', b (D d')) - (∑ g, b g)))
        = (∑ g, a g * b g) - ((∑ g, a g) * (∑ g, b g)) / (G:ℝ))
    (hV2 : bootE G (fun D => ((∑ d, b (D d)) - (∑ g, b g)) * ((∑ d', b (D d')) - (∑ g, b g)))
        = (∑ g, b g * b g) - ((∑ g, b g) * (∑ g, b g)) / (G:ℝ))
    (hkey : bootE G (fun D => (((∑ g, b g) * ((∑ d, a (D d)) - (∑ g, a g)) - (∑ g, a g) * ((∑ d, b (D d)) - (∑ g, b g))) * ((∑ d, b (D d)) - (∑ g, b g))) / ((∑ g, b g) ^ 2 * ∑ d, b (D d))) + bootE G (fun D => (((∑ d, b (D d)) - (∑ g, b g)) ^ 2 * ((∑ g, b g) * ((∑ d, a (D d)) - (∑ g, a g)) - (∑ g, a g) * ((∑ d, b (D d)) - (∑ g, b g)))) / ((∑ g, b g) ^ 3 * ∑ d, b (D d))) = -(((∑ g, a g) * (∑ g, b g * b g) - (∑ g, b g) * (∑ g, a g * b g)) / ((∑ g, b g) ^ 3))) :
    bootE G (fun D => (∑ d, a (D d)) / (∑ d, b (D d)))
      = ((∑ g, a g) / (∑ g, b g))
        + (((∑ g, a g) * (∑ g, b g * b g) - (∑ g, b g) * (∑ g, a g * b g))
            / ((∑ g, b g) ^ 3))
        + bootE G (fun D => (((∑ d, b (D d)) - (∑ g, b g)) ^ 2
            * ((∑ g, b g) * ((∑ d, a (D d)) - (∑ g, a g))
              - (∑ g, a g) * ((∑ d, b (D d)) - (∑ g, b g))))
            / ((∑ g, b g) ^ 3 * (∑ d, b (D d)))) := by

  have hSa : bootE G (fun D => ∑ d, a (D d)) = ∑ g, a g := bootstrap_totals_exact hG a
  have hSb : bootE G (fun D => ∑ d, b (D d)) = ∑ g, b g := bootstrap_totals_exact hG b
  have hBpos : 0 < ∑ g, b g := by
    apply Finset.sum_pos (fun g _ => hb g)
    exact ⟨⟨0, hG⟩, mem_univ _⟩
  have hSbD : ∀ D : Fin G → Fin G, 0 < ∑ d, b (D d) := by
    intro D
    apply Finset.sum_pos (fun d _ => hb (D d))
    exact ⟨⟨0, hG⟩, mem_univ _⟩
  have hre := bootstrap_ratio_exact hG a b hb
  have hp1 : ∀ D : Fin G → Fin G,
      ((∑ g, b g) * ∑ d, a (D d) - (∑ g, a g) * ∑ d, b (D d))
          / ((∑ g, b g) * ∑ d, b (D d))
      = ((∑ g, b g) * ((∑ d, a (D d)) - (∑ g, a g))
          - (∑ g, a g) * ((∑ d, b (D d)) - (∑ g, b g)))
          / ((∑ g, b g) * ∑ d, b (D d)) := by
    intro D
    ring
  rw [bootE_congr hp1] at hre
  have hp2 : ∀ D : Fin G → Fin G,
      ((∑ g, b g) * ((∑ d, a (D d)) - (∑ g, a g)) - (∑ g, a g) * ((∑ d, b (D d)) - (∑ g, b g)))
          / ((∑ g, b g) * ∑ d, b (D d))
      = (((∑ g, b g) * ((∑ d, a (D d)) - (∑ g, a g))
            - (∑ g, a g) * ((∑ d, b (D d)) - (∑ g, b g))) / ((∑ g, b g) ^ 2))
        + (((∑ g, b g) * ((∑ d, a (D d)) - (∑ g, a g))
              - (∑ g, a g) * ((∑ d, b (D d)) - (∑ g, b g)))
            * ((∑ d, b (D d)) - (∑ g, b g)))
          / (-((∑ g, b g) ^ 2 * ∑ d, b (D d))) := by
    intro D
    field_simp [(hSbD D).ne', hBpos.ne']
    ring_nf
  rw [bootE_congr hp2] at hre
  

  rw [bootE_add] at hre
  have heU : ∀ D : Fin G → Fin G, (∑ d, a (D d)) - (∑ g, a g)
      = (∑ d, a (D d)) + (-(∑ g, a g)) := fun D => by ring
  have hU0 : bootE G (fun D => (∑ d, a (D d)) - (∑ g, a g)) = 0 := by
    rw [bootE_congr heU, bootE_add, bootE_const hG, hSa]
    ring
  have heV : ∀ D : Fin G → Fin G, (∑ d, b (D d)) - (∑ g, b g)
      = (∑ d, b (D d)) + (-(∑ g, b g)) := fun D => by ring
  have hV0 : bootE G (fun D => (∑ d, b (D d)) - (∑ g, b g)) = 0 := by
    rw [bootE_congr heV, bootE_add, bootE_const hG, hSb]
    ring

  have hp3 : ∀ D : Fin G → Fin G,
        (((∑ g, b g) * ((∑ d, a (D d)) - (∑ g, a g)) - (∑ g, a g) * ((∑ d, b (D d)) - (∑ g, b g)))
              * ((∑ d, b (D d)) - (∑ g, b g)))
            / (-((∑ g, b g) ^ 2 * ∑ d, b (D d)))
        = -(((∑ g, b g) * ((∑ d, a (D d)) - (∑ g, a g)) - (∑ g, a g) * ((∑ d, b (D d)) - (∑ g, b g)))
              * ((∑ d, b (D d)) - (∑ g, b g)))
            / ((∑ g, b g) ^ 2 * ∑ d, b (D d)) := by
      intro D
      ring
  rw [bootE_congr hp3] at hre
  have hsum : ∀ D : Fin G → Fin G,
    -(((∑ g, b g) * ((∑ d, a (D d)) - (∑ g, a g)) - (∑ g, a g) * ((∑ d, b (D d)) - (∑ g, b g))) * ((∑ d, b (D d)) - (∑ g, b g))) / ((∑ g, b g) ^ 2 * ∑ d, b (D d))
      + (((∑ g, b g) * ((∑ d, a (D d)) - (∑ g, a g)) - (∑ g, a g) * ((∑ d, b (D d)) - (∑ g, b g))) * ((∑ d, b (D d)) - (∑ g, b g))) / ((∑ g, b g) ^ 2 * ∑ d, b (D d)) = 0 := by
    intro D
    field_simp [(hSbD D).ne', hBpos.ne']
    ring
  have hzero : bootE G (fun D => -(((∑ g, b g) * ((∑ d, a (D d)) - (∑ g, a g)) - (∑ g, a g) * ((∑ d, b (D d)) - (∑ g, b g))) * ((∑ d, b (D d)) - (∑ g, b g))) / ((∑ g, b g) ^ 2 * ∑ d, b (D d))) + bootE G (fun D => (((∑ g, b g) * ((∑ d, a (D d)) - (∑ g, a g)) - (∑ g, a g) * ((∑ d, b (D d)) - (∑ g, b g))) * ((∑ d, b (D d)) - (∑ g, b g))) / ((∑ g, b g) ^ 2 * ∑ d, b (D d))) = 0 := by
    conv_lhs => rw [← bootE_add]
    rw [bootE_congr hsum, bootE_const hG]
  have hsecond : bootE G (fun D => -(((∑ g, b g) * ((∑ d, a (D d)) - (∑ g, a g)) - (∑ g, a g) * ((∑ d, b (D d)) - (∑ g, b g))) * ((∑ d, b (D d)) - (∑ g, b g))) / ((∑ g, b g) ^ 2 * ∑ d, b (D d))) = -(bootE G (fun D => (((∑ g, b g) * ((∑ d, a (D d)) - (∑ g, a g)) - (∑ g, a g) * ((∑ d, b (D d)) - (∑ g, b g))) * ((∑ d, b (D d)) - (∑ g, b g))) / ((∑ g, b g) ^ 2 * ∑ d, b (D d)))) := by
    linear_combination hzero
  rw [hsecond] at hre
  have hL0 : bootE G (fun D => (((∑ g, b g) * ((∑ d, a (D d)) - (∑ g, a g)) - (∑ g, a g) * ((∑ d, b (D d)) - (∑ g, b g))) / ((∑ g, b g) ^ 2))) = 0 := by
    have hp : ∀ D : Fin G → Fin G,
        (((∑ g, b g) * ((∑ d, a (D d)) - (∑ g, a g)) - (∑ g, a g) * ((∑ d, b (D d)) - (∑ g, b g))) / ((∑ g, b g) ^ 2))
        = ((1:ℝ) / ((∑ g, b g) ^ 2)) * ((∑ g, b g) * ((∑ d, a (D d)) - (∑ g, a g)) - (∑ g, a g) * ((∑ d, b (D d)) - (∑ g, b g))) := by
      intro D
      field_simp [hBpos.ne']
    rw [bootE_congr hp, bootE_smul]
    have he : ∀ D : Fin G → Fin G,
        ((∑ g, b g) * ((∑ d, a (D d)) - (∑ g, a g)) - (∑ g, a g) * ((∑ d, b (D d)) - (∑ g, b g)))
        = (∑ g, b g) * ((∑ d, a (D d)) - (∑ g, a g)) + (-(∑ g, a g)) * ((∑ d, b (D d)) - (∑ g, b g)) := fun D => by ring
    rw [bootE_congr he, bootE_add, bootE_smul, bootE_smul, hU0, hV0]
    ring

  rw [hL0] at hre
  linarith [hkey]

