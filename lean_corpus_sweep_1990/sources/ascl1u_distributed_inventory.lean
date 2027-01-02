/- UGCS-ENV-212 ascl1u/distributed-inventory: correct_answer empty completion0; parsed.answer None -1.0; model_set==target_set exact set equality ->1 else -1 discrete {1,-1,0};
   single func weight1. Basis points x10000 Int. -/
def inv_bp (empty : Bool) (ansNone : Bool) (setEq : Bool) : Int :=
  if empty then 0 else if ansNone then -10000 else if setEq then 10000 else -10000
example : inv_bp false false true = 10000 := by decide
example : inv_bp false false false = -10000 := by decide
example : inv_bp false true false = -10000 := by decide
example : inv_bp true false false = 0 := by decide
def reward_bp (e a s : Bool) : Int := inv_bp e a s
example : reward_bp false false false = -10000 := by decide
