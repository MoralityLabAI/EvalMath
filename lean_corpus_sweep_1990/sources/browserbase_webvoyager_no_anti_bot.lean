/- UGCS-ENV-248 browserbase_webvoyager_no_anti_bot: ## Score definition exact arithmetic Episode reward = judge_task_completion(...) -> 1.0 if judge LLM says yes else 0.0 binary {1.0,0.0}; weight 1.0 si (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
