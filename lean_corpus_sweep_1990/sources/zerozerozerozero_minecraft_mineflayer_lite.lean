/- UGCS-ENV-2306 zerozerozerozero_minecraft_mineflayer_lite: ## Score definition exact arithmetic scenarios/base.py compu binary sole weight1 bool channel; formula cited analysis.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
