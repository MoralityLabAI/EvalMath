/- UGCS-ENV-339 prime_community_polars_env: ## Score definition exact arithmetic  Score granularity per episode: single binary 0.0/1.0 from correctness_reward = state.get("test_score", 0.0) * we (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
