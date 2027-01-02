/- UGCS-ENV-454 primeintellect_i3_code: ## Score definition exact arithmetic - Per episode: reward = 1.0 * passed = 1.0 iff report["passed"] true i.e. total>0 A (binary channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
