/- UGCS-ENV-500 primeintellect/ddbc: judge_score correct yes/no default no return1 yes else0 binary weight1; confidence metrics weight0.
   Basis points x10000 Int bool yes. -/
def c_bp (yes:Bool):Int := if yes then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b:Bool):Int := c_bp b
example : reward_bp false = 0 := by decide
