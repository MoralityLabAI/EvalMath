/- UGCS-ENV-223 dmnsh001/realworldqa: rf match bold **A** strip upper equal answer upper int True short-circuit or whole content upper equal; binary 0/1 weights default1.
   Basis points x10000 Int bools boldEq fallbackEq noMatch. -/
def rw_bp (boldEq fallbackEq : Bool) : Int := if boldEq || fallbackEq then 10000 else 0
example : rw_bp true false = 10000 := by decide
example : rw_bp false false = 0 := by decide
example : rw_bp false true = 10000 := by decide
def reward_bp (b f : Bool) : Int := rw_bp b f
example : reward_bp false false = 0 := by decide
