/- UGCS-ENV-641 oso_pico_dsl_v0: ## Score definition exact arithmetic  - Episode reward = 1.0 * exact_match + 0.0 * format_valid (weights=[1.0, (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
