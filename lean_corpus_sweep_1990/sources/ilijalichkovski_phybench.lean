/- UGCS-ENV-582 ilijalichkovski_phybench: ## Score definition exact arithmetic  Episode reward = EED_reward*1.0 + accuracy*0.5 + format*0.2 (phybench.py (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
