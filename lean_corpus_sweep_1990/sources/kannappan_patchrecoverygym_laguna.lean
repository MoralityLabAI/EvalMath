/- UGCS-ENV-230 kannappan/patchrecoverygym-laguna: default reward_mode hidden hidden_tests_pass delegates RecoveryBench binary bool passed noErr weight default1;
   shaped modes separate not formalized here. Basis points x10000 Int bools. -/
def h_bp (passed noErr : Bool) : Int := if passed && noErr then 10000 else 0
example : h_bp true true = 10000 := by decide
example : h_bp true false = 0 := by decide
example : h_bp false true = 0 := by decide
def reward_bp (p e : Bool) : Int := h_bp p e
example : reward_bp false false = 0 := by decide
