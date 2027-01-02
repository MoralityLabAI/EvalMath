/- UGCS-ENV-325 primeintellect_swebench_pro_synth_train: ## Score definition exact arithmetic - `resolved(episode) = 1.0 if pytest exit_code == 0 else 0.0` (binary; no partial credit from exit-code channel). (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
