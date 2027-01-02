/- UGCS-ENV-236 neuramance/rust2idris-hashchain-ledger-verifier: four-field conjunction exact binary all-or-nothing weight1; episode reward exactly bool channel weight1.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
