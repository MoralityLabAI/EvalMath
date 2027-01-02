/- UGCS-ENV-484 prime_community_arc_agi_tool: ## Score definition exact arithmetic  Episode reward arc_tool_reward_func binary 1.0/0.0 output == expected_output after (binary channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
