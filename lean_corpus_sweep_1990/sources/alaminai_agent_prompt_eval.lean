/- UGCS-ENV-1058 alaminai/agent-prompt-eval: capped return min(score,1.0) no floor components +0.1 funcName OR registry substring bool;
   json block ok +0.2, function_name/parameters keys +0.2, expected_function substring +0.3, param mentions frac 0.2*mentions/len; exceptions0 bools.
   Basis points x10000 Int bools mentions len. -/
def ape_bp (a jsonOk keys expf : Bool) (mentions lenp : Int) : Int :=
 let s := (if a then 1000 else 0)+(if jsonOk then 2000 else 0)+(if keys then 2000 else 0)+(if expf then 3000 else 0)+(if lenp>0 then (2000*mentions)/lenp else 0);
 if s>10000 then 10000 else s
example : ape_bp true true true true 2 2 = 10000 := by decide
example : ape_bp true false false false 0 0 = 1000 := by decide
example : ape_bp false true true true 1 2 = 8000 := by decide
example : ape_bp false false false false 0 5 = 0 := by decide
def reward_bp (a j k e:Bool) (m l:Int) : Int := ape_bp a j k e m l
example : reward_bp false true true true 0 1 = 7000 := by decide
