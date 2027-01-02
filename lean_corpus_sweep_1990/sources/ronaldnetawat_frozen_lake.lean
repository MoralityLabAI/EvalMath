/- UGCS-ENV-2008 ronaldnetawat/frozen-lake: goal won1 hole-0.5 else0 weight1; efficiency only won 0.5*max0(1-steps/max) weight1; format0.1 bool;
   negative channel exists; exact Int bp floors. -/
def goal_bp (won hole : Bool) : Int := if won then 10000 else if hole then -5000 else 0
example : goal_bp true false = 10000 := by decide
example : goal_bp false true = -5000 := by decide
example : goal_bp false false = 0 := by decide
def eff3_bp (won : Bool) (steps mx : Int) : Int :=
 if !won then 0 else let r := (5000*(mx-steps))/mx; if r<0 then 0 else r
example : eff3_bp true 0 10 = 5000 := by decide
example : eff3_bp true 10 10 = 0 := by decide
example : eff3_bp false 0 10 = 0 := by decide
def reward_bp (won hole : Bool) (steps mx : Int) (f : Bool) : Int :=
 goal_bp won hole + eff3_bp won steps mx + (if f then 1000 else 0)
example : reward_bp true false 0 10 true = 16000 := by decide
example : reward_bp false true 10 10 false = -5000 := by decide
example : reward_bp false false 5 10 true = 1000 := by decide
