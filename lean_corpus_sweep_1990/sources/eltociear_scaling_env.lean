/- UGCS-ENV-380 eltociear_scaling_env: ## Score definition exact arithmetic state["test_score"] = 1.0 if _rows_equal(actual, expected) else 0.0 (scaling_env.py:205 post_rollout :1 (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
