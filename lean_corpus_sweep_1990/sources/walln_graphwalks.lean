/- UGCS-ENV-354 walln_graphwalks: ## Score definition exact arithmetic  - exact episode reward: parse gate first (`failed_to_parse -> 0.0`), then `1.0 if set(sampled)==set(truth) else  (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
