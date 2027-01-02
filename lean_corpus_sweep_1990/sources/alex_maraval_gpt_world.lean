/- UGCS-ENV-243 alex_maraval_gpt_world: ## Score definition exact arithmetic - Rubric build_rubric: add_reward_func(_reward_total, weight=1.0); metrics _solved_metric (1.0 iff state.solved), (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
