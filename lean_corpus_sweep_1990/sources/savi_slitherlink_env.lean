/- UGCS-ENV-663 savi_slitherlink_env: ## Score definition exact arithmetic - Weighted sum quoted weights [3.0, 1.0, 0.6, 0.4, 0.3, -0.5, -0.02]; com (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
