/- UGCS-ENV-1358 dais_succession_fr: ## Score definition exact arithmetic scoring.py `_noter`/doc all-values exact bool conjunction tout_ou_rien channel weight1.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
