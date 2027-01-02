/- UGCS-ENV-572 gagan3012_ag_q_rag: ## Score definition exact arithmetic  reward = weighted sum over RubricGroup flattened funcs/weights (RubricGr (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
