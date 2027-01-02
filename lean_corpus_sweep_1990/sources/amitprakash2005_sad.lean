/- UGCS-ENV-373 amitprakash2005_sad: ## Score definition exact arithmetic Episode reward = 1.0 * accuracy_reward(...) (weights=[1.0] sad.py:55; weighted sum rubric.py:348 def sc (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
