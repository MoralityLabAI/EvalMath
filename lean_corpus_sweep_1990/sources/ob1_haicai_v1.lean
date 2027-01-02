/- UGCS-ENV-638 ob1_haicai_v1: ## Score definition exact arithmetic reward = 0.5*forma + 0.5*ortografia exactly weights (:53,65). forma = sum (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
