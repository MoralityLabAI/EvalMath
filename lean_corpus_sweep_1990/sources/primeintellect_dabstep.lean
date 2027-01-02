/- UGCS-ENV-301 primeintellect_dabstep: ## Score definition exact arithmetic answer_accuracy(answer,state): model_answer=state["final_answer"]; is_correct=question_scorer(str(model_answer),  (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
