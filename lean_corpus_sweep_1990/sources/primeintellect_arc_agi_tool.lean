/- UGCS-ENV-498 primeintellect/arc-agi-tool: submit_fn arc_reward 1.0 if norm_preview==norm_expected else0 binary weight1.
   Basis points x10000 Int bool eq. -/
def c_bp (eq : Bool) : Int := if eq then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
