/- UGCS-ENV-324 primeintellect_swebench_pro_eval30: ## Score definition exact arithmetic - `resolved(episode) = 1.0 if reward_txt.strip() == "1" else 0.0` where reward_txt = `/logs/verifier/reward.txt`  (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
