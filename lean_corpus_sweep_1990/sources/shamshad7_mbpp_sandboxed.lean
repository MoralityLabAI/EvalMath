/- UGCS-ENV-10 shamshad7/mbpp-sandboxed: pass_rate = passed/total per-test docker exit 0, weight [1.0].
   Scores in basis points (x10000) to keep kernel reduction fast; source mbpp_sandboxed.py pass_rate. -/
def pass_rate_bp (passed total : Int) : Int := if total = 0 then 0 else passed * 10000 / total
example : pass_rate_bp 3 4 = 7500 := by decide
example : pass_rate_bp 0 4 = 0 := by decide
example : pass_rate_bp 0 0 = 0 := by decide
example : pass_rate_bp 4 4 = 10000 := by decide
example : pass_rate_bp 1 3 = 3333 := by decide
-- no parsed code branch returns 0.0
def reward_bp (parsed : Bool) (passed total : Int) : Int := if !parsed then 0 else pass_rate_bp passed total
example : reward_bp false 3 4 = 0 := by decide
example : reward_bp true 3 4 = 7500 := by decide
