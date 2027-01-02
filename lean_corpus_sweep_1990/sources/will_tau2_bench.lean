/- UGCS-ENV-357 will_tau2_bench: ## Score definition exact arithmetic - Episode reward = 1.0 * reward_info.reward (vf.Rubric funcs=[evaluate_tau2_task], weights=[1.0]; verifiers Rubri (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
