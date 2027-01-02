/- UGCS-ENV-329 primeintellect_uncertaintybench: ## Score definition exact arithmetic exact_match(parser,completion,answer): return 1.0 if parser.parse_answer(completion)==answer else 0.0 exact equal (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
