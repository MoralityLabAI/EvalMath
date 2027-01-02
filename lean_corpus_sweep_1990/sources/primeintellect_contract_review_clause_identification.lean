/- UGCS-ENV-412 primeintellect_contract_review_clause_identification: ## Score definition exact arithmetic - Episode reward = 0.7*correct + 0.2*format + 0.1*efficiency (Rubric.score_rollout sum func*w (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
