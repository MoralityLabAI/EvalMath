/- UGCS-ENV-1060 alaminai/agent-prompt-eval-xlam-60k: agent_prompt_reward_v2 same heuristic as v2 completion list fragility; capped min(score,1.0) no floor;
   +0.1 name/function substring bool; json ok +0.2; name/function_name key +0.2; arguments/parameters key +0.2; expected substring DEAD branch excluded; alive max0.7 cap never binding.
   Basis points x10000 Int bools sum clamp. -/
def ap3_bp (a jsonOk nameKey argsKey : Bool) : Int :=
 let s := (if a then 1000 else 0)+(if jsonOk then 2000 else 0)+(if nameKey then 2000 else 0)+(if argsKey then 2000 else 0);
 if s>10000 then 10000 else s
example : ap3_bp true true true true = 7000 := by decide
example : ap3_bp false false false false = 0 := by decide
example : ap3_bp true false false false = 1000 := by decide
def reward_bp (a j nk ak:Bool) : Int := ap3_bp a j nk ak
example : reward_bp false true true true = 6000 := by decide
