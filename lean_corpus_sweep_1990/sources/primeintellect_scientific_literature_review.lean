/- UGCS-ENV-425 primeintellect_scientific_literature_review: ## Score definition exact arithmetic - Episode reward = 0.2*format + 0.8*content_accuracy (Rubric.score_rollout sum func*weight).  (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
