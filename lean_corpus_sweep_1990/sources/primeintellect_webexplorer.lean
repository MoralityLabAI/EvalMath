/- UGCS-ENV-426 primeintellect_webexplorer: ## Score definition exact arithmetic - Episode reward: `return 1.0 if result == "yes" else 0.0` where result from `re.search(r"cor (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
