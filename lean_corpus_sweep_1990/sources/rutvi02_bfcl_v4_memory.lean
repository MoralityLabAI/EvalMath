/- UGCS-ENV-343 rutvi02_bfcl_v4_memory: ## Score definition exact arithmetic Per scored question episode: reward = 1.0 iff (a) a graded assistant message exists (last assistant message witho (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
