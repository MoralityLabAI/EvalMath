/- UGCS-ENV-851 o_taisei_conductor_workflow: ## Score definition exact arithmetic R = w_corr*s_correct + w_fmt*f_fmt + w_exec*f_exec +  (binary/exact channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
