/- UGCS-ENV-414 primeintellect_enterprise_ops_gym: ## Score definition exact arithmetic - reward = 1.0 iff verifier_results non-empty AND every result["passed"] true; else 0.0 (bool (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
