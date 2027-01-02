/- UGCS-ENV-833 my_solo_team_frank_python_coding_base: ## Score definition exact arithmetic reward = 1.0 if passed else 0.0 where passed = run_si (binary/exact channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
