/- UGCS-ENV-202 amitprakash2005/aiderpolyglot: rubric funcs lambda state 1.0 if state tests_passed else0.0 weights [1.0] binary exactly.
   Basis points x10000 Int bool passed. -/
def ap_bp (passed : Bool) : Int := if passed then 10000 else 0
example : ap_bp true = 10000 := by decide
example : ap_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := ap_bp b
example : reward_bp false = 0 := by decide
