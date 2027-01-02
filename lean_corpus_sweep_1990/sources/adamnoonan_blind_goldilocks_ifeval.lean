/- UGCS-ENV-1049 adamnoonan/blind-goldilocks-ifeval: combined_reward (1-hidden_weight0.5)*visible+0.5*hidden bool channels default blind arm; control hw0 R visible only.
   Basis points x10000 Int bools vis hid. -/
def c_bp (vis hid:Bool):Int := (if vis then 5000 else 0)+(if hid then 5000 else 0)
example : c_bp true true = 10000 := by decide
example : c_bp true false = 5000 := by decide
example : c_bp false true = 5000 := by decide
example : c_bp false false = 0 := by decide
def reward_bp (v h:Bool):Int := c_bp v h
example : reward_bp true false = 5000 := by decide
