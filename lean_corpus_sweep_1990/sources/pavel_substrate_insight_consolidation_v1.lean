/- UGCS-ENV-1944 pavel_substrate_insight_consolidation_v1: ## Score definition exact arithmetic Per rollout (episode) t binary verify/judge/exact bool channel weight1; opaque internals cited analysis.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
