/- UGCS-ENV-264 jcbmrshll_tensor_puzzles: ## Score definition exact arithmetic Episode reward R in {0.0, 1.0} exactly: `return 1.0 if passed else 0.0` where passed = (sandbox returncode == 0)  (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
