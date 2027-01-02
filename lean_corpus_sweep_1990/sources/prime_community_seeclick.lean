/- UGCS-ENV-340 prime_community_seeclick: ## Score definition exact arithmetic  Verifier type: geometric containment exact rule; no judge LLM; no unit tests; answer bbox held in info (dataset) (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
