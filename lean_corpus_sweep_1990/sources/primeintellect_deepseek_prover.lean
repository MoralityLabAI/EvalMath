/- UGCS-ENV-302 primeintellect_deepseek_prover: ## Score definition exact arithmetic - Same arithmetic as the Lean base (see primeintellect_goedel_pset.md for the full derivation, identical code pat (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
