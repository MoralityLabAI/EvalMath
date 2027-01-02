/- UGCS-ENV-335 prime_community_bigbench_bbh: ## Score definition exact arithmetic  Score granularity per episode: binary 1.0/0.0 single turn weight 1.0; no per-step rewards; no partial credit. pa (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
