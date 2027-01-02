/- UGCS-ENV-89 adityapuranik/indic-ifeval: _score mean of binary per-instruction follows sum(out.follow_instruction_list)/n, n==0 ->0.0; strict weight 1.0. -/
def mean_bp (s n : Int) : Int := if n = 0 then 0 else s / n
example : mean_bp 70000 7 = 10000 := by decide
example : mean_bp 0 0 = 0 := by decide
example : mean_bp 35000 7 = 5000 := by decide
