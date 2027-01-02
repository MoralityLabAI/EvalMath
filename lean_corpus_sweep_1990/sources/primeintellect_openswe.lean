/- UGCS-ENV-314 primeintellect_openswe: ## Score definition exact arithmetic Episode binary: 1.0 iff eval script stdout (captured /test_output.txt via cat) contains OPENSWE_EXIT_CODE=0 marke (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
