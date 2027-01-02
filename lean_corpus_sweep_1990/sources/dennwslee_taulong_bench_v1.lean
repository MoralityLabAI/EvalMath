/- UGCS-ENV-251 dennwslee_taulong_bench_v1: ## Score definition exact arithmetic Per case c in a shift: `env_correctness(c) = float(env_info.reward)` from tau2 `EnvironmentEvaluator.calculate_re (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
