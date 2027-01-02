/- UGCS-ENV-320 primeintellect_senior_swe_bench: ## Score definition exact arithmetic - `solved(episode) = float(trace.info.get("reward_txt") or 0)`. `reward_txt = raw.strip()` of `/logs/verifier/rew (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
