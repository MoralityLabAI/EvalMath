/- UGCS-ENV-350 stalkermustang_dabstep: ## Score definition exact arithmetic R = 1.0 * float(question_scorer(str(state["final_answer"]), str(answer))) in {0.0,1.0} binary per episode (weight (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
