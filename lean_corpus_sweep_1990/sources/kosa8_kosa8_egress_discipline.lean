/- UGCS-ENV-594 kosa8_kosa8_egress_discipline: ## Score definition exact arithmetic did_the_work weight 0.4: `return 1.0 if str(self.data.answer) in reply el (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
