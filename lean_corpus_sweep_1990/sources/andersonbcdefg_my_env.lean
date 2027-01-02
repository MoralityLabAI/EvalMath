/- UGCS-ENV-365 andersonbcdefg/my-env: reward correctness + tool_bonus single func default weight1;
   correctness 1 iff str(answer) in doc ids parsed JSON else0; tool_bonus calls<=5 0.1*calls else0.5-0.1*(calls-5) negative beyond10 unbound.
   Basis points x10000 Int. -/
def an_bp (correct : Bool) (calls : Int) : Int :=
  let tb := if calls <= 5 then 1000 * calls else 5000 - 1000 * (calls - 5);
  (if correct then 10000 else 0) + tb
example : an_bp true 5 = 15000 := by decide
example : an_bp true 3 = 13000 := by decide
example : an_bp true 8 = 12000 := by decide
example : an_bp false 0 = 0 := by decide
def reward_bp (c : Bool) (n : Int) : Int := an_bp c n
example : reward_bp true 12 = 8000 := by decide
