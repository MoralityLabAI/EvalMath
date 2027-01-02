/- UGCS-ENV-177 13point5/opencode-continual-learning: dummy_success_reward float(_agent_succeeded) conjunction stop_condition agent_completed && !agent_timed_out && agent_exit_code==0 && error is None ->1.0 else0.0;
   agent_succeeded identical via add_metric weight0. Basis points x10000 Int bool conjunction. -/
def succ_bp (stopOk notTimed exit0 noErr : Bool) : Int :=
  if stopOk && notTimed && exit0 && noErr then 10000 else 0
example : succ_bp true true true true = 10000 := by decide
example : succ_bp true true false true = 0 := by decide
def reward_bp (a b c d : Bool) : Int := succ_bp a b c d
example : reward_bp true true true false = 0 := by decide
