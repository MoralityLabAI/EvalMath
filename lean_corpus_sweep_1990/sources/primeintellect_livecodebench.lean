/- UGCS-ENV-458 primeintellect_livecodebench: ## Score definition exact arithmetic - Episode reward (taskset.py passed): `return 1.0 if report["passed"] else 0.0`; no (binary channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
