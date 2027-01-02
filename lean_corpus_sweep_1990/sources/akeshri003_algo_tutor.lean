/- UGCS-ENV-1057 akeshri003/algo-tutor: weights [format0.2 structure0.3 correctness0.4 explanation_bonus0.1] all binary channels;
   reward=0.2*format+0.3*structure+0.4*correctness+0.1*explanation bp weighted sum max10000. -/
def algo_bp (f s c e : Bool) : Int :=
 (if f then 2000 else 0)+(if s then 3000 else 0)+(if c then 4000 else 0)+(if e then 1000 else 0)
example : algo_bp true true true true = 10000 := by decide
example : algo_bp true false false false = 2000 := by decide
example : algo_bp false false true false = 4000 := by decide
def reward_bp (f s c e : Bool) : Int := algo_bp f s c e
example : reward_bp false false false true = 1000 := by decide
