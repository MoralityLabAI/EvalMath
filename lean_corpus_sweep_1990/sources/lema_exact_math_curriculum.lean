/- UGCS-ENV-385 lema_exact_math_curriculum: ## Score definition exact arithmetic  Input extraction: `completion_text(completion)` takes the LAST assistant message's content; dict or ob (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
