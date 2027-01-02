/- UGCS-ENV-490 prime_community_med_agent_bench: ## Score definition exact arithmetic  Episode reward = medagent_bench_reward_func*1.0 binary 1/0 exact quote `return 1 i (binary channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
