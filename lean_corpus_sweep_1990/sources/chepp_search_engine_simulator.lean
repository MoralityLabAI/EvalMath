/- UGCS-ENV-37 chepp/search-engine-simulator: weights [0.2,0.35,0.2,0.25] sum 1.0; code_syntax ast.parse ok 1.0 else 0.0 binary. -/
example : (2000 + 3500 + 2000 + 2500 : Int) = 10000 := by decide
def syn_bp (ok : Bool) : Int := if ok then 10000 else 0
example : syn_bp true = 10000 := by decide
example : syn_bp false = 0 := by decide
