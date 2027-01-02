/- UGCS-ENV-183 anushka/awm-harness-1k: shaped_reward(completion,info) awm_harness_1k.py:662-702;
   r=0; any_call +0.1; hit target_op in tool-name seq +0.4; success target-named call paired tool response starts HTTP 2 +0.5; return r max1.0.
   Basis points x10000 Int bools. -/
def shaped_bp (anyCall hit success : Bool) : Int :=
  let r := (if anyCall then 1000 else 0) + (if hit then 4000 else 0) + (if success then 5000 else 0);
  r
example : shaped_bp true true true = 10000 := by decide
example : shaped_bp true false false = 1000 := by decide
example : shaped_bp false true false = 4000 := by decide
example : shaped_bp false false true = 5000 := by decide
def reward_bp (a h s : Bool) : Int := shaped_bp a h s
example : reward_bp true true false = 5000 := by decide
