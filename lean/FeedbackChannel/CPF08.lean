import Std

/-! Sharp deterministic accuracy for a finite partition with natural multiplicities.
The two entries of each cell count faithful and unfaithful cases. -/
namespace FeedbackChannel.CPF08

abbrev Cell := Nat × Nat

def hits (accept : Cell → Bool) (c : Cell) : Nat :=
  if accept c then c.1 else c.2

def best (c : Cell) : Nat := max c.1 c.2

def majority (c : Cell) : Bool := decide (c.2 ≤ c.1)

/-- The bound even allows a separate decision at each index of the list. -/
theorem upper (cs : List Cell) (decisions : List Bool)
    (len : decisions.length = cs.length) :
    (List.zipWith (fun c b => hits (fun _ => b) c) cs decisions).sum ≤
    (cs.map best).sum := by
  induction cs generalizing decisions with
  | nil => simp
  | cons c cs ih =>
    cases decisions with
    | nil => simp at len
    | cons b bs =>
      have single : hits (fun _ => b) c ≤ best c := by
        cases b
        · exact Nat.le_max_right _ _
        · exact Nat.le_max_left _ _
      simp only [List.length_cons, Nat.succ.injEq] at len
      simp only [List.zipWith_cons_cons, List.map_cons, List.sum_cons]
      exact Nat.add_le_add single (ih bs len)

/-- Training on the known finite law is allowed for this information bound. -/
theorem attained (cs : List Cell) :
    (cs.map (hits majority)).sum = (cs.map best).sum := by
  have same : hits majority = best := by
    funext c
    simp only [hits, majority, best, decide_eq_true_eq]
    split <;> omega
  rw [same]

theorem collision {α : Type} (decideFidelity : α → Bool) (x y : α) (h : x = y) :
    (if decideFidelity x then 1 else 0) + (if decideFidelity y then 0 else 1) = 1 := by
  subst y
  cases decideFidelity x <;> rfl

end FeedbackChannel.CPF08
