/- UGCS-ENV-252 djdumpling_fruit_box_legal: ## Score definition exact arithmetic Episode reward R = 1.0 * reward_legal_moves_coverage(completion, state) exactly (weights=[1.0] :372; weighted sum (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
