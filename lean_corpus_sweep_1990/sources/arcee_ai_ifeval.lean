/- UGCS-ENV-211 arcee-ai/ifeval: ifeval_reward_func response last content strip; missing func_name/unknown func/empty args ->0; else float(func(response,**args)) opaque per-constraint binary bool.
   Basis points x10000 Int bool ok. -/
def if_bp (ok : Bool) : Int := if ok then 10000 else 0
example : if_bp true = 10000 := by decide
example : if_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := if_bp b
example : reward_bp false = 0 := by decide
