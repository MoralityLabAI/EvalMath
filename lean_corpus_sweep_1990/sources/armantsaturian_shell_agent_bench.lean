/- UGCS-ENV-715 armantsaturian_shell_agent_bench: ## Score definition exact arithmetic  Let `TP = 1.0 if state.get("tests_passed") else 0.0` (binary/exact channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
