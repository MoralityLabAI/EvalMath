/- UGCS-ENV-272 llm_wizard_nemotron_r2e_verified_v1: ## Score definition exact arithmetic  solved() (taskset.py, @vf.reward(weight=1.0)): _restore_tests -> run `/bin/bash {TRUSTED_TEST_RUNNER} 2>&1` (TRU (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
