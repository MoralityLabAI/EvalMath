/- UGCS-ENV-575 harleycooper_cree1865_dictionary_qa: ## Score definition exact arithmetic  Episode reward = 0.20*exact + 0.25*containment + 0.20*orthography + 0.20 (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
