/- UGCS-ENV-718 ascl1u_wiki_nav: ## Score definition exact arithmetic goal_reward: 1.0 if state.reached_target else 0.0 (bi (binary/exact channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
