/- UGCS-ENV-395 primeintellect_officeqa_pro_v2: ## Score definition exact arithmetic - `accuracy(episode) = score_answer(gt_answer, trace.last_reply, tolerance=0.0)`:   - `predicted, _ = e (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
