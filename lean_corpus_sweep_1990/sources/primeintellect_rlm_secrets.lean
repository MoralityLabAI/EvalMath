/- UGCS-ENV-468 primeintellect_rlm_secrets: ## Score definition exact arithmetic - correct_answer(state, answer): final_answer = state.get("final_answer",""); retur (binary channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
