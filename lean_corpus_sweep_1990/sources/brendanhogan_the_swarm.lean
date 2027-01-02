/- UGCS-ENV-1294 brendanhogan_the_swarm: ## Score definition exact arithmetic ant_colony_core quoted: passed ok err None and min homes quota bool conjunction branches cited.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
