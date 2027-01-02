/- UGCS-ENV-881 techtree_techtree_v02_conformance: ## Score definition exact arithmetic reward = 1.0 if reply.strip()==expected else 0.0 exac (binary/exact channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
