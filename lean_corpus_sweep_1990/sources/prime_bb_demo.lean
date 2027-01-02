/- UGCS-ENV-334 prime_bb_demo: ## Score definition exact arithmetic  Episode reward = judge_reward_func: judge LLM reply parsed `1.0 if "yes" in judge_response.lower() else 0.0` — b (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
