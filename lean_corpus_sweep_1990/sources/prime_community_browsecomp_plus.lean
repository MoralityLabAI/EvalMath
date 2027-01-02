/- UGCS-ENV-429 prime_community_browsecomp_plus: ## Score definition exact arithmetic  Episode reward = correctness*1.0 + evidence_recall*0.2 + gold_recall*0.3 + tool_call_count*0 (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
