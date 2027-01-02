/- UGCS-ENV-492 prime_community_mini_swe_agent_bench: ## Score definition exact arithmetic  Episode reward = task_correct*1.0 = completed_instances count from evaluation json (binary channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
