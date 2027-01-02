/- UGCS-ENV-166 abugoot/bioreasoning-phenotype: aggregate renormalized total/total_w over GT steps (env.py:329);
   DEFAULT_REWARD_WEIGHTS target .15 moa .15 pathways .25 phenotype .45 sum 1.0; per-step F1 set / exact-normalized moa / piecewise viability.
   Basis points x10000 (F1 internals x10000). -/
def f1_bp (tp fp fn : Int) : Int :=
  let p := tp * 10000 / (tp + fp);
  let r := tp * 10000 / (tp + fn);
  2 * p * r / (p + r)
example : f1_bp 4 1 1 = 8000 := by decide
example : f1_bp 4 0 0 = 10000 := by decide
example : f1_bp 0 1 1 = 0 := by decide
def moa_bp (eq : Bool) : Int := if eq then 10000 else 0
example : moa_bp true = 10000 := by decide
example : moa_bp false = 0 := by decide
def viability_bp (errH : Int) : Int :=
  if errH <= 25 then 10000
  else if errH >= 200 then 0
  else let s := 10000 - (errH - 25) * 10000 / 175; if s < 0 then 0 else s
example : viability_bp 25 = 10000 := by decide
example : viability_bp 200 = 0 := by decide
example : viability_bp 100 = 5715 := by decide
example : (1500 + 1500 + 2500 + 4500 : Int) = 10000 := by decide
