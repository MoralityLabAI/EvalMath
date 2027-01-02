/- UGCS-ENV-246 browserbase_gaia: ## Score definition exact arithmetic  Episode reward = judge_answer * 1.0 (single func weight 1.0). judge_answer gaia.py L119-141 (reward body L139-14 (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
