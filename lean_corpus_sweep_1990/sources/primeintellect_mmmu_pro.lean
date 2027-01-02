/- UGCS-ENV-311 primeintellect_mmmu_pro: ## Score definition exact arithmetic - `correct_answer(episode) = 1.0 if parsed == self.data.answer else 0.0` with `parsed = parse_multi_choice_respon (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
