/- UGCS-ENV-250 chef_replay_labs_benchmark: ## Score definition exact arithmetic  reward = 1.0 if verifier.verify(response_text, {"ground_truth": ground_truth, "id": info.get("id","eval")}).corr (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
