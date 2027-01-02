/- UGCS-ENV-214 aymaneo/agentclinic-nejm: accuracy_reward weights [1.0] return1 if ok else0; ok gold extraction/compare opaque binary.
   Basis points x10000 Int bool ok. -/
def ac_bp (ok : Bool) : Int := if ok then 10000 else 0
example : ac_bp true = 10000 := by decide
example : ac_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := ac_bp b
example : reward_bp false = 0 := by decide
