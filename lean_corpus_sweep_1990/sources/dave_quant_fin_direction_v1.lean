/- UGCS-ENV-364 dave-quant/fin-direction-v1: episode reward exact_match*1.0 + calibrated_confidence*1.0 where exact float answer.lower in last_reply.lower {0,1};
   calibrated_confidence 1 if percent in last_reply else0 despite docstring metric decorator reward weight1. Sum two bool channels bp max20000. -/
def fin_bp (exact conf : Bool) : Int := (if exact then 10000 else 0) + (if conf then 10000 else 0)
example : fin_bp true true = 20000 := by decide
example : fin_bp true false = 10000 := by decide
example : fin_bp false true = 10000 := by decide
example : fin_bp false false = 0 := by decide
def reward_bp (e c : Bool) : Int := fin_bp e c
example : reward_bp true false = 10000 := by decide
