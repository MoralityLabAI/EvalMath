/- UGCS-ENV-2013 roseche_and_operator: ## Score definition exact arithmetic Episode reward = 0.85*a binary grader bool channel; exact formula cited in analysis not kernel-reduced offline.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
