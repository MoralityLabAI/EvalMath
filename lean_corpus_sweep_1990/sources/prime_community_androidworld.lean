/- UGCS-ENV-483 prime_community_androidworld: ## Score definition exact arithmetic  Episode reward evaluate_task_run*1.0 = task.is_successful(emulator_env) float 0.0- (binary channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
