/- UGCS-ENV-407 primeintellect_advanced_patent_q_and_a: ## Score definition exact arithmetic  - Episode reward = judge_reward_func * weight 1.0 (funcs=[judge_reward_func] weights=[1.0];  (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
