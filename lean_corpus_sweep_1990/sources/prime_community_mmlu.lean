/- UGCS-ENV-338 prime_community_mmlu: ## Score definition exact arithmetic  reward = exact_match*1.0 (add_reward_func default weight 1.0 per Rubric.add_reward_func(func, weight=1.0) tmp/v0 (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
