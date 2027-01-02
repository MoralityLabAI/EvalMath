/- UGCS-ENV-519 primeintellect/science-env: headline correct_answer weight1 binary OR math verify/judge weight0 excluded.
   Basis points x10000 Int bool ok. -/
def c_bp (ok:Bool):Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b:Bool):Int := c_bp b
example : reward_bp false = 0 := by decide
