/- UGCS-ENV-1043 13point5_tldraw: ## Score definition exact arithmetic render_and_score(comple validator pass binary bool channel weight1 fail-closed errors0.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
