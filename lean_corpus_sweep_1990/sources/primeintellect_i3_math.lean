/- UGCS-ENV-304 primeintellect_i3_math: ## Score definition exact arithmetic - `i3_math/verify.py`: if `"<think>" in pred and "</think>" not in pred: print(0.0)`; `pred = pred.split("</think (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
