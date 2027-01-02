/- UGCS-ENV-1239 ascl1u/shadow-state: compute_shadow_reward correct exact string equality count/max active questions frac [0,1] weight1 no active0 exact Int bp.
   Basis points x10000 Int correct max. -/
def shadow_bp (correct maxq : Int) : Int := if maxq <= 0 then 0 else (correct*10000)/maxq
example : shadow_bp 3 4 = 7500 := by decide
example : shadow_bp 4 4 = 10000 := by decide
example : shadow_bp 0 4 = 0 := by decide
example : shadow_bp 0 0 = 0 := by decide
def reward_bp (c m : Int) : Int := shadow_bp c m
example : reward_bp 1 2 = 5000 := by decide
