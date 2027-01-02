/- UGCS-ENV-1970 praesidiumsystems_long_horizon_medical_agent_benchmark_vet_clinic_ops: ## Score definition exact arithmetic  Episode: openenv_rewar binary sole weight1 bool channel; formula cited analysis.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
