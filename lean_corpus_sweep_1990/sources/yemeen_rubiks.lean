/- UGCS-ENV-359 yemeen_rubiks: ## Score definition exact arithmetic  Per rollout (episode = one scrambled cube, up to `max_turns=100` moves), scoring happens once after the rollout  (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
