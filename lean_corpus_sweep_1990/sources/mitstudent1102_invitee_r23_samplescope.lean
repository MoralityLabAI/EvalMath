/- UGCS-ENV-828 mitstudent1102_invitee_r23_samplescope: ## Score definition exact arithmetic  UNAVAILABLE — no scoring arithmetic exists in the pu (binary/exact channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
