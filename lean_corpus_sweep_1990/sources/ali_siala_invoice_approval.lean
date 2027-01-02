/- UGCS-ENV-1 ali_siala/invoice-approval: binary per episode final==gold all-or-nothing (ap/grader.py score 1.0 if final==gold else 0.0);
   snapshot final_db captured by cleanup before scoring; not final -> 0.0. -/
def score_bp (eq hasFinal : Bool) : Int := if !hasFinal then 0 else if eq then 10000 else 0
example : score_bp true true = 10000 := by decide
example : score_bp false true = 0 := by decide
example : score_bp true false = 0 := by decide
