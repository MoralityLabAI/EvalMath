/- UGCS-ENV-854 periastra_labs_periastra_pcb_emi_rlvr: ## Score definition exact arithmetic  evaluate_pcb_design: bounds check fabrication bounds (binary/exact channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
