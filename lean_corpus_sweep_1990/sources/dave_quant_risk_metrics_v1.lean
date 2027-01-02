/- UGCS-ENV-375 dave_quant_risk_metrics_v1: ## Score definition exact arithmetic  Task generation (risk_metrics_v1.py:26-87): `rng = random.Random(9999)` (:28) fixed seed shared across (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
