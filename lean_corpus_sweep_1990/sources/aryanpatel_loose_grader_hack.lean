/- UGCS-ENV-1234 aryanpatel_loose_grader_hack: ## Score definition exact arithmetic  `grading.grade` signal default loose grader bool gold-in-distinct channel weight1 branches strict/mixed/hardened config.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
