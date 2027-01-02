/- UGCS-ENV-267 joeljose_pandas_agent_v1: ## Score definition exact arithmetic Episode reward = passed(trace)*1.0, single reward func weight 1.0 (taskset.py:168,176) so episode reward binary { (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
