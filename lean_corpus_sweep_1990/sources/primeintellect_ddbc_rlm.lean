/- UGCS-ENV-502 primeintellect/ddbc-rlm: judge_reward_func err SerperAPIError0; judge correct yes/no default no result1 yes else0 binary weight1; penalties weight0.
   Basis points x10000 Int bools err yes. -/
def d_bp (err yes:Bool):Int := if err then 0 else if yes then 10000 else 0
example : d_bp false true = 10000 := by decide
example : d_bp false false = 0 := by decide
example : d_bp true true = 0 := by decide
def reward_bp (e y:Bool):Int := d_bp e y
example : reward_bp false false = 0 := by decide
