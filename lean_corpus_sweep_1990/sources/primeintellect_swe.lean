/- UGCS-ENV-995 primeintellect_swe: ## Score definition exact arithmetic (default r2e backend) - _run_tests runs tas binary verify/judge/exact bool channel weight1; opaque internals cited analysis.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
