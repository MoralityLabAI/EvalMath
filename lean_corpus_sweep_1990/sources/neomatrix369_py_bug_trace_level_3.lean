/- UGCS-ENV-388 neomatrix369_py_bug_trace_level_3: ## Score definition exact arithmetic  Episode-level (rollout-stage) reward, one value per rollout:  1. Take the **last assistant message con (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
