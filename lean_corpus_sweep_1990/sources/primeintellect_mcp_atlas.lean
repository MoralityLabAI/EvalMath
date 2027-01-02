/- UGCS-ENV-394 primeintellect_mcp_atlas: ## Score definition exact arithmetic - Per episode: reward fn value = float(result.parsed) if parsed is not None else 0.0, where parsed = ju (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
