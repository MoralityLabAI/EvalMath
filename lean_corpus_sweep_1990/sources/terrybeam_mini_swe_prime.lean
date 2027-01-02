/- UGCS-ENV-353 terrybeam_mini_swe_prime: ## Score definition exact arithmetic reward = 1.0 iff normalize(reply)==normalize(reference answer); else 0.0. Single component weight 1.0 (`exact_com (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
