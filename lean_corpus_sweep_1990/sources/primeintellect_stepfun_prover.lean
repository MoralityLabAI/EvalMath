/- UGCS-ENV-323 primeintellect_stepfun_prover: ## Score definition exact arithmetic - Episode reward = 1.0 * (1.0 if is_complete else 0.0) + 0.0*num_turns (framework weighted sum; single func weigh (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
