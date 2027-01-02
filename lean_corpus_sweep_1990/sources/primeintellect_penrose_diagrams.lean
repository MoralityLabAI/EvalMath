/- UGCS-ENV-466 primeintellect_penrose_diagrams: ## Score definition exact arithmetic compilation_reward_func: code=parser.parse_answer(completion); empty -> 0.0; img=co (binary channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
