/- UGCS-ENV-281 michael_kinetic_my_env: ## Score definition exact arithmetic  reward = 1.0 if completion[-1]['content'] == answer else 0.0 (my_env.py:7) - full last assistant message string  (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
