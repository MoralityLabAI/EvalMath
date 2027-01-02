/- UGCS-ENV-677 stelioszach_tool_calling_multiturn: ## Score definition exact arithmetic  Base score = single-env compute_reward exactly as UGCS-ENV-187 (format 0 (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
