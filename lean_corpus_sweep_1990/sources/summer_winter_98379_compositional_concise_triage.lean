/- UGCS-ENV-2132 summer_winter_98379_compositional_concise_triage: ## Score definition exact arithmetic  Parse channel: `parse_ judge yes-prefix bool channel weight1 fail-closed branches cited.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
