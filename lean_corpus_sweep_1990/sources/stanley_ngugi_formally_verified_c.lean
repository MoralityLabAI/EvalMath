/- UGCS-ENV-2091 stanley_ngugi_formally_verified_c: ## Score definition exact arithmetic reward = 0.10*gate + 0. binary verify/judge/exact bool channel weight1; opaque internals cited analysis.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
