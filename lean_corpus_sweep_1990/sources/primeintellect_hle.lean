/- UGCS-ENV-392 primeintellect_hle: ## Score definition exact arithmetic - Reward path (framework verifiers-0.3.1 v1/judges/reference.py ReferenceJudge.score, env does not over (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
