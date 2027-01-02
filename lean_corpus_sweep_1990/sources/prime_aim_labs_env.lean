/- UGCS-ENV-479 prime_aim_labs_env: ## Score definition exact arithmetic Episode reward = accuracy_reward(state) = hits/attempts if attempts>0 else 0.0 (fai (binary channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
