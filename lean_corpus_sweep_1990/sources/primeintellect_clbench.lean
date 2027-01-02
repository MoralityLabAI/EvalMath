/- UGCS-ENV-300 primeintellect_clbench: ## Score definition exact arithmetic - correct reward weight 1.0: response = trace.last_reply; empty strip -> metrics judge 0/0 return 0.0; judge.eval (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
