/- UGCS-ENV-271 kyleskutt_prime_rh_research: ## Score definition exact arithmetic  _score(predicted, expected): exact normalized string equal -> 1.0 (894-898); else parse ints; diff==0 ->1.0; dif (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
