/- UGCS-ENV-544 brendanhogan_stump_thyself: ## Score definition exact arithmetic taskset stumped reward weight1.0 docstring quoted "0.3.1 stump_reward: 1  (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
