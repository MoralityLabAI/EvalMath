/- UGCS-ENV-275 medarc_healthbench: ## Score definition exact arithmetic  reward_healthbench(prompt, completion, info, state) weight 1.0 (117-208): raw_completion=completion[-1].content; (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
