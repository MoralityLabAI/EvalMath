/- UGCS-ENV-547 candukuri_lights_out: ## Score definition exact arithmetic vf unnormalized weighted sum reward=sum(reward_i*weight_i): reward = 0.2* (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
