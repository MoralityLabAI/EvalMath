/- UGCS-ENV-1553 iceberg_nexum_deal_folder_test: ## Score definition exact arithmetic native_debt_assumption_ judge yes-prefix bool channel weight1 fail-closed branches cited.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
