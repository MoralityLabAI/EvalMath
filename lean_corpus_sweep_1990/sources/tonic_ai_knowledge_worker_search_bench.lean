/- UGCS-ENV-2179 tonic_ai_knowledge_worker_search_bench: ## Score definition exact arithmetic Semantic shapes (thread judge letter-A bool channel weight1 fail-closed branches cited.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
