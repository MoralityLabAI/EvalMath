/- UGCS-ENV-309 primeintellect_mmlu_pro: ## Score definition exact arithmetic correct(trace)=vf.verify_boxed_math_answer(last_reply, gold letter) boolean exact binary weight 1.0; vf.verify_bo (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
