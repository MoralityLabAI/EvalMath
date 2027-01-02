/- UGCS-ENV-294 paradise_diplomacy_env: ## Score definition exact arithmetic  Per episode old-API weighted sum, single func weight 1.0 (diplomacy_env.py:101; rubrics/rubric.py:370-377): rewa (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
