/- UGCS-ENV-540 brendanhogan_build_the_harness: ## Score definition exact arithmetic Scoring per try docstring quoted: passed reward weight1 0.3.1 pass_reward (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
