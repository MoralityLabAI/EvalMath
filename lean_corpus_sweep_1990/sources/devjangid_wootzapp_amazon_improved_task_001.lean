/- UGCS-ENV-1383 devjangid_wootzapp_amazon_improved_task_001: ## Score definition exact arithmetic  Per item policy `score binary channel weight1 bool; branches cited analysis.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
