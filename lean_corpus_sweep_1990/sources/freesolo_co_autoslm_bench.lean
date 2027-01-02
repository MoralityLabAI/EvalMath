/- UGCS-ENV-569 freesolo_co_autoslm_bench: ## Score definition exact arithmetic reward per rollout = `correct(completion, answer) * weight 1.0` = `1.0 if (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
