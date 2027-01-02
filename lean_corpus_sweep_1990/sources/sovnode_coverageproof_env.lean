/- UGCS-ENV-403 sovnode_coverageproof_env: ## Score definition exact arithmetic reward_extractive(completion, answer): text=_completion_text; views=[whole, final-paragraph tail] via r (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
