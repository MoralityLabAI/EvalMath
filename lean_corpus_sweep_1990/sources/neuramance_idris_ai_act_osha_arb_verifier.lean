/- UGCS-ENV-841 neuramance_idris_ai_act_osha_arb_verifier: ## Score definition exact arithmetic  Episode reward binary 1.0 / 0.0, all-or-nothing over (binary/exact channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
