/- UGCS-ENV-534 amirmohseni_curvebench_env: ## Score definition exact arithmetic tree_reward (240-254): parse gt edges; content None -> 0.0; parse_tree_fr (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
