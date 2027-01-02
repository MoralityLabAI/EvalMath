/- UGCS-ENV-550 dave_quant_funding_carry_v1: ## Score definition exact arithmetic Episode reward = float(answer.lower() in last_reply.lower()) in {0.0, 1.0 (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
