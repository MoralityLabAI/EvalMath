/- UGCS-ENV-505 primeintellect/goedel-pset: lean_compiled return1 if compiled else0 binary weight1 sig tampered0; episode reward exactly bool channel weight1.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
