/- UGCS-ENV-587 jwilksbooth_dcopf_grid_verifiers: ## Score definition exact arithmetic  rubric funcs=[fmt, feas, opt, cong] weights=[0.10, 0.30, 0.50, 0.10] = R (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
