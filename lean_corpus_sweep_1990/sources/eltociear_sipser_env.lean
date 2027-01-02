/- UGCS-ENV-381 eltociear_sipser_env: ## Score definition exact arithmetic The model's execute_code runs in the sandbox with itertools/re preloaded and execs base64 code writing  (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
