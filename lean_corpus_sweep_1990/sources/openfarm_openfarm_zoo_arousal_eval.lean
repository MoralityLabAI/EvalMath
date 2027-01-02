/- UGCS-ENV-1930 openfarm_openfarm_zoo_arousal_eval: ## Score definition exact arithmetic  `ZooArousalRubric.accu binary return-1-if bool channel weight1 branches cited.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
