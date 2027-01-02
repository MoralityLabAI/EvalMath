/- UGCS-ENV-303 primeintellect_general_agent: ## Score definition exact arithmetic - checks(): agent DB reconstructed from trace.state.db via task_db.model_validate if not None; db_hash: load task (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
