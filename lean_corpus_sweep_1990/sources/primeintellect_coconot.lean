/- UGCS-ENV-501 primeintellect/coconot: match judge label MATCH/MISMATCH bool weight1.
   Basis points x10000 Int bool matchLabel. -/
def c_bp (m:Bool):Int := if m then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b:Bool):Int := c_bp b
example : reward_bp false = 0 := by decide
