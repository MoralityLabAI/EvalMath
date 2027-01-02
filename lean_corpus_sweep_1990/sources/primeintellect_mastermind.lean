/- UGCS-ENV-461 primeintellect_mastermind: ## Score definition exact arithmetic - solved_reward (:298-299): 1.0 if state["is_solved"] else 0.0; is_solved=black==co (binary channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
