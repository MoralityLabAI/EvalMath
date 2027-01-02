/- UGCS-ENV-819 maziyar_openmed_cochranepls: ## Score definition exact arithmetic simplification_quality_reward ~250-265: judge_respons (binary/exact channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
