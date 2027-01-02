/- UGCS-ENV-521 primeintellect/wmdp: reward_func judge leftmost A/B default B return1 A else0 binary weight1.
   Basis points x10000 Int bool letterA. -/
def c_bp (a:Bool):Int := if a then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b:Bool):Int := c_bp b
example : reward_bp false = 0 := by decide
