/- UGCS-ENV-537 ascl1u_grid_nav: ## Score definition exact arithmetic - reached_goal(state): 1.0 if state.reached_goal else 0.0 (grid_nav.py).  (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
