/- UGCS-ENV-207 anshu/gpqa-diamond: gpqa_reward_func model_choice parse or empty; return1 if strip().upper()==answer.strip().upper() else0 binary.
   Basis points x10000 Int bool eqUpper. -/
def g_bp (eqUpper : Bool) : Int := if eqUpper then 10000 else 0
example : g_bp true = 10000 := by decide
example : g_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := g_bp b
example : reward_bp false = 0 := by decide
