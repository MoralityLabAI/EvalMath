/- UGCS-ENV-581 iinmotion_algebra_steps: ## Score definition exact arithmetic reward = 0.6*answer_correct + 0.3*steps_valid + 0.1*format_ok exactly wei (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
