/- UGCS-ENV-422 primeintellect_s1_deepresearch: ## Score definition exact arithmetic  Binary per episode under reward key `correct`, weight 1.0. Exact arithmetic (framework tree  (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
