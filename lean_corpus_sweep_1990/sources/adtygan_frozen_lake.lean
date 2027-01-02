/- UGCS-ENV-527 adtygan_frozen_lake: ## Score definition exact arithmetic Episode reward R = 1.0*success_reward + 0.3*progress_reward + 0.1*step_pe (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
