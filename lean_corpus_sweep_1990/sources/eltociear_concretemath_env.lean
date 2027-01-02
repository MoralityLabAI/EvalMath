/- UGCS-ENV-255 eltociear_concretemath_env: ## Score definition exact arithmetic One episode = one task rollout in sandbox with up to max_turns=5 tool-use turns (:70); reward computed once per e (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
