/- UGCS-ENV-653 priyanshi507_software_futures: ## Score definition exact arithmetic brier_reward quoted: `if p is None: return 0.0; return 1.0 - (p - (1.0 if (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
