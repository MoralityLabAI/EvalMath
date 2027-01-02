/- UGCS-ENV-201 alaminai/agent-prompt-eval-xlam-60k-v3: agent_prompt_reward_v3 completed branch score0;
   tool_result success in lower +0.3; parameter_mismatches -0.1*len; execution_errors -0.2*len; clamp min(max(score,0),1).
   Basis points x10000 Int. -/
def apr_bp (toolSuccess : Bool) (mismatch execErr : Int) : Int :=
  let s := (if toolSuccess then 3000 else 0) - mismatch * 1000 - execErr * 2000;
  let s2 := if s < 0 then 0 else s;
  if s2 > 10000 then 10000 else s2
example : apr_bp true 0 0 = 3000 := by decide
example : apr_bp true 1 1 = 0 := by decide
example : apr_bp false 0 0 = 0 := by decide
def reward_bp (b : Bool) (m e : Int) : Int := apr_bp b m e
example : reward_bp true 0 3 = 0 := by decide
