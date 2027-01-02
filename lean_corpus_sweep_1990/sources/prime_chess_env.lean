/- UGCS-ENV-480 prime_chess_env: ## Score definition exact arithmetic - game_outcome(state): result state.get("result"): "1-0" -> 1.0; "1/2-1/2" -> 0.5;  (binary channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
