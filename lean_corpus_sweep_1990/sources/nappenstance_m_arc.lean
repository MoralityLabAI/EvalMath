/- UGCS-ENV-283 nappenstance_m_arc: ## Score definition exact arithmetic accuracy_fn weight 1.0 binary correct per task variant (multiple_choice_accuracy llm_answer answer_letter answer_ (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
