/- UGCS-ENV-92 allan/surrogate-discovery: episode reward = 0.35*final_answer_accuracy + 0.2*field_accuracy + 0.2*rank_regret_score + 0.1*required_tools_used + 0.1*evaluation_efficiency + 0.05*no_distractor_tools weights sum 1.0. -/
example : (3500 + 2000 + 2000 + 1000 + 1000 + 500 : Int) = 10000 := by decide
def ans_bp (ok : Bool) : Int := if ok then 10000 else 0
example : ans_bp true = 10000 := by decide
example : ans_bp false = 0 := by decide
