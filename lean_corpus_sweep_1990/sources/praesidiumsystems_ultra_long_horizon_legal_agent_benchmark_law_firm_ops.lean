/- UGCS-ENV-858 praesidiumsystems_ultra_long_horizon_legal_agent_benchmark_law_firm_ops: ## Score definition exact arithmetic  Per step: reward = 1.0 iff task verifier.py process  (binary/exact channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
