/- UGCS-ENV-401 prime_patent_office_action_v1: ## Score definition exact arithmetic Episode reward = rubric_score value * weight 1.0 (scoring_utils.py:102-103 _fw3 reward += value*weight; (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
