/- UGCS-ENV-783 icodeservice4u_efm_engineering_audits: ## Score definition exact arithmetic Binary episode: reward.txt = 1 iff efm-ir grade exit  (binary/exact channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
