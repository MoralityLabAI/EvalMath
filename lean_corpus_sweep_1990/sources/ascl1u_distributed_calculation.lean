/- UGCS-ENV-1237 ascl1u_distributed_calculation: ## Score definition exact arithmetic correct_answer(completi binary return-1-if bool channel weight1 branches cited.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
