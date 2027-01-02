/- UGCS-ENV-74 allan/science-gym: rubric weights [0.3,0.2,0.2,0.1,0.1,0.1] sum 1.0; final_decision_accuracy binary tiers;
   field_accuracy float tolerance abs<=0.025 else equality, checks/total if total else 0.0. Thousandths. -/
def dec_bp (ok : Bool) : Int := if ok then 10000 else 0
example : dec_bp true = 10000 := by decide
example : dec_bp false = 0 := by decide
def tol (o e : Int) : Bool := (o - e).natAbs <= 25
example : tol 1000 1020 = true := by decide
example : tol 1000 1030 = false := by decide
def field_bp (c t : Int) : Int := if t = 0 then 0 else c * 10000 / t
example : field_bp 3 4 = 7500 := by decide
example : (3000 + 2000 + 2000 + 1000 + 1000 + 1000 : Int) = 10000 := by decide
