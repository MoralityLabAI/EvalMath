/- UGCS-ENV-2026 sam_fraser_scientific_math_critpt: ## Score definition exact arithmetic  - `critpt_reward` = wo binary bool channel weight cited branches.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
