/- UGCS-ENV-574 halfounce_exact_determinant: ## Score definition exact arithmetic reward = verify_determinant(meta["A"], ans) = 1.0 iff _det_of(key)==v whe (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
