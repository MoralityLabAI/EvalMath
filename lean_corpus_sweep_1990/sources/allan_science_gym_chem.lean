/- UGCS-ENV-72 allan/science-gym-chem: weighted sum weights [0.38,0.18,0.16,0.05,0.04,0.04,0.12,0.03] sum 1.0;
   final_answer_accuracy binary compound_id+decision exact; field_accuracy fraction. -/
example : (3800 + 1800 + 1600 + 500 + 400 + 400 + 1200 + 300 : Int) = 10000 := by decide
def ans_bp (ok : Bool) : Int := if ok then 10000 else 0
example : ans_bp true = 10000 := by decide
example : ans_bp false = 0 := by decide
