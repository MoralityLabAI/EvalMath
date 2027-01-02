/- UGCS-ENV-1626 jmedina9_crystal_generation: ## Score definition exact arithmetic build_rubric branches:  default composition branch fully_correct bool weight1 other branch weights config cited.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
