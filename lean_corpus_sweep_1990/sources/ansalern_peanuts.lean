/- UGCS-ENV-206 ansalern/peanuts: weighted_reward last assistant content strip lower == peanuts constant ->1 else0 binary weights [1.0].
   Basis points x10000 Int bool eq. -/
def pn_bp (eq : Bool) : Int := if eq then 10000 else 0
example : pn_bp true = 10000 := by decide
example : pn_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := pn_bp b
example : reward_bp true = 10000 := by decide
