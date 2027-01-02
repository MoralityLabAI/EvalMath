/- UGCS-ENV-590 kalomaze_retry_updated: ## Score definition exact arithmetic  Per-attempt base score (retry_updated.py:73-80): `total = sum(s_i * w_i) (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
