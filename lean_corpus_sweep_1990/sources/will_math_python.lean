/- UGCS-ENV-2279 will_math_python: ## Score definition exact arithmetic  Episode reward = math_ math_rubric correct_answer bool channel weight1 tool contribution unknown cited.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
