/- UGCS-ENV-336 prime_community_gutenberg_env: ## Score definition exact arithmetic  Episode reward binary 1.0/0.0 weight 1.0; per-step no rewards; judge non-deterministic gpt-4.1-mini default. pas (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
