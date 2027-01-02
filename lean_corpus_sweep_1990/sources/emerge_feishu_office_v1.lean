/- UGCS-ENV-1445 emerge_feishu_office_v1: ## Score definition exact arithmetic Episode = one task roll binary bool channel weight cited branches.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
