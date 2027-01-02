/- UGCS-ENV-180 alfaxad/genomegym-brca1: correct_and_calibrated_reward weight1.0;
   y=1 if answer LOF else0; prediction_lof = p_lof>=0.5; correct binary; brier=(p_lof-y)^2; reward=1-brier;
   penalty=max(0,tool_call_penalty)*count_tool_calls; reward=max(0,reward-penalty). Basis points x10000 Int plofbp. -/
def reward_bp (plofbp y : Int) (toolCalls penaltyPerCall : Int) : Int :=
  let diff := plofbp - y;
  let brier := diff * diff / 10000;
  let r := 10000 - brier;
  let pen := (if toolCalls < 0 then 0 else toolCalls) * penaltyPerCall;
  let r2 := r - pen;
  if r2 < 0 then 0 else r2
example : reward_bp 8000 10000 0 1000 = 9600 := by decide
example : reward_bp 2000 0 0 1000 = 9600 := by decide
example : reward_bp 8000 10000 2 1000 = 7600 := by decide
example : reward_bp 2000 10000 0 1000 = 3600 := by decide
