/- UGCS-ENV-199 agurung/flawedfictions: weights binary_reward1.0 binary_format0 line_id0 line_id_format0 -> episode reward=1.0*binary_accuracy exactly;
   binary_accuracy pred None0 else1 iff eq binary. Basis points x10000 Int bool eq notNone. -/
def acc_bp (notNone eq : Bool) : Int := if !notNone then 0 else if eq then 10000 else 0
example : acc_bp true true = 10000 := by decide
example : acc_bp true false = 0 := by decide
example : acc_bp false true = 0 := by decide
def reward_bp (n e : Bool) : Int := acc_bp n e
example : reward_bp false false = 0 := by decide
