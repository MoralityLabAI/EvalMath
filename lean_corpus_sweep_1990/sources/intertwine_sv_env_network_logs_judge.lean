/- UGCS-ENV-263 intertwine_sv_env_network_logs_judge: ## Score definition exact arithmetic judge_reward(prompt, completion, answer, state, judge, **kwargs) (:96-104): result=await judge(prompt,completion, (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
