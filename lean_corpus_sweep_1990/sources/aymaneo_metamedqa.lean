/- UGCS-ENV-217 metamedqa: accuracy_reward first-letter binary weights [1.0]; episode reward exactly 0/1 bool isCorrect weight1.
   Basis points x10000 Int bool. -/
def c_bp (isCorrect : Bool) : Int := if isCorrect then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
