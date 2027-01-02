/- UGCS-ENV-469 primeintellect_rust_cargo: ## Score definition exact arithmetic - Static funcs (rust_cargo.py): non_empty_reward counts stripped lines skipping `li (binary channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
