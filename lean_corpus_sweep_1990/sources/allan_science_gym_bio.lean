/- UGCS-ENV-75 allan/science-gym-bio: weighted-sum rubric; final_answer_accuracy binary variant+decision exact; field_accuracy float tol 0.02 else equality correct/len(expected). Thousandths tol 20. -/
def ans_bp (ok : Bool) : Int := if ok then 10000 else 0
example : ans_bp true = 10000 := by decide
example : ans_bp false = 0 := by decide
def tol (o e : Int) : Bool := (o - e).natAbs <= 20
example : tol 1000 1015 = true := by decide
example : tol 1000 1025 = false := by decide
def field_bp (c n : Int) : Int := if n = 0 then 0 else c * 10000 / n
example : field_bp 3 4 = 7500 := by decide
