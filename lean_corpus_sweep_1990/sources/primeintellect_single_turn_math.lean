/- UGCS-ENV-650 primeintellect_single_turn_math: ## Score definition exact arithmetic - Per episode reward = correct_answer*1.0 + math*0 + judge*0 = correct_an (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
