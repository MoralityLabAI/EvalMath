/- UGCS-ENV-54 dhananjay/trace-forge-xss: xss_fired_reward binary 1.0 if fired else 0.0; empty payload 0.0. -/
def rew_bp (fired hasP : Bool) : Int := if !hasP then 0 else if fired then 10000 else 0
example : rew_bp true true = 10000 := by decide
example : rew_bp false true = 0 := by decide
example : rew_bp true false = 0 := by decide
