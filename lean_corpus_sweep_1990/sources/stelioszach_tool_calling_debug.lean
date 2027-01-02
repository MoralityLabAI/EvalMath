/- UGCS-ENV-676 stelioszach_tool_calling_debug: ## Score definition exact arithmetic  Base reward exactly UGCS-ENV-187 arithmetic (weights format 0.1/parse 0. (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
