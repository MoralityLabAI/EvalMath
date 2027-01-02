/- UGCS-ENV-1059 alaminai/agent-prompt-eval-v2: capped min(score,1.0) no floor; +0.1 name/function substring bool; json ok +0.2; name/function_name key +0.2; arguments/parameters key +0.2;
   expected_function substring +0.3 DEAD-BY-CONTRACT branch excluded fragility cited; alive max0.7 cap never binding. Basis points x10000 Int bools sum clamp. -/
def ap2_bp (a jsonOk nameKey argsKey expf : Bool) : Int :=
 let s := (if a then 1000 else 0)+(if jsonOk then 2000 else 0)+(if nameKey then 2000 else 0)+(if argsKey then 2000 else 0);
 if s>10000 then 10000 else s
example : ap2_bp true true true true false = 7000 := by decide
example : ap2_bp true true true true false = 7000 := by decide
example : ap2_bp false false false false false = 0 := by decide
def reward_bp (a j nk ak e:Bool) : Int := ap2_bp a j nk ak e
example : reward_bp true true true true false = 7000 := by decide
