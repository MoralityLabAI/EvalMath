/- UGCS-ENV-23 capa/order-fulfillment: rubric weights [1.0,0.5,0.3,0.8,0.2] UNNORMALIZED sum 2.8 (source __init__.py line 495).
   Basis points x10000 => episode max 28000. correctness baseline (score/checks)*0.5+0.5 line 310; efficiency tiers lines 333-341. -/
def correctness_bp (score checks : Int) : Int :=
  let s := score * 5000 / checks + 5000;
  if s > 10000 then 10000 else s
example : correctness_bp 4 4 = 10000 := by decide
example : correctness_bp 0 4 = 5000 := by decide
def eff_bp (optimal mentioned : Int) : Int :=
  if mentioned <= 0 then 3000
  else
    let r := optimal * 10000 / mentioned;
    if r > 12000 then 10000 else if r > 8000 then 8000 else if r > 5000 then 5000 else 2000
example : eff_bp 10000 5000 = 10000 := by decide
example : eff_bp 10000 9000 = 8000 := by decide
example : eff_bp 10000 20000 = 2000 := by decide
example : eff_bp 10000 0 = 3000 := by decide
example : (10000 + 5000 + 3000 + 8000 + 2000 : Int) = 28000 := by decide
