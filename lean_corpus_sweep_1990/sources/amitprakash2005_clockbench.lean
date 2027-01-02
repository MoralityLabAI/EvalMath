/- UGCS-ENV-203 amitprakash2005/clockbench: _clockbench_reward_fn per task compare append1 if ok else0 over4 tasks; return sum/len quarter steps {0,.25,.5,.75,1}.
   Basis points x10000 Int okCount. -/
def cb_bp (okCount : Int) : Int := okCount * 2500
example : cb_bp 4 = 10000 := by decide
example : cb_bp 1 = 2500 := by decide
example : cb_bp 0 = 0 := by decide
def reward_bp (n : Int) : Int := cb_bp n
example : reward_bp 3 = 7500 := by decide
