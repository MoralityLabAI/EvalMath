/- UGCS-ENV-204 amitprakash2005/hle-web-py: judge_score regex correct: (yes|no) miss default no; return1 if yes else0 binary weight default1.
   Basis points x10000 Int bool yes. -/
def hle_bp (yes : Bool) : Int := if yes then 10000 else 0
example : hle_bp true = 10000 := by decide
example : hle_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := hle_bp b
example : reward_bp false = 0 := by decide
