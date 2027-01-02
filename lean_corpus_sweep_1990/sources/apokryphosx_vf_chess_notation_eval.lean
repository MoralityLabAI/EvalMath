/- UGCS-ENV-1228 apokryphosx/vf-chess-notation-eval: exact_match parser parse_answer==answer binary weight1 branches cited; episode reward exactly bool channel weight1.
   Basis points x10000 Int bool ok. -/
def c_bp (ok:Bool):Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b:Bool):Int := c_bp b
example : reward_bp false = 0 := by decide
