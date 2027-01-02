/- UGCS-ENV-213 austindixson/dynamic-goldilocks-ifeval: combined_reward_func return (1-HIDDEN_WEIGHT0.3)*visible +0.3*hidden blend; adaptive num_active_checks controller mid-run.
   Basis points x10000 Int bools. -/
def blend_bp (v h : Bool) : Int := (if v then 7000 else 0) + (if h then 3000 else 0)
example : blend_bp true true = 10000 := by decide
example : blend_bp true false = 7000 := by decide
example : blend_bp false true = 3000 := by decide
def reward_bp (v h : Bool) : Int := blend_bp v h
example : reward_bp false false = 0 := by decide
