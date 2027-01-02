/- UGCS-ENV-190 dmnsh001/next-js-v2: rf v_pass eval_vitest_pass or exit==0; passed bool; score=1.0 if passed else0.0 binary;
   restore failure eval_vitest_exit=-1 pass False ->0. Basis points x10000 Int bool. -/
def vitest_bp (passed : Bool) : Int := if passed then 10000 else 0
example : vitest_bp true = 10000 := by decide
example : vitest_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := vitest_bp b
example : reward_bp false = 0 := by decide
