/- UGCS-ENV-413 primeintellect_creative_writing: ## Score definition exact arithmetic calculate_power_mean(grades, p=0.5): q1_q8 grades Q1..Q8 craft; q9 grades element; missing -> (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
