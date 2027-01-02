/- UGCS-ENV-316 primeintellect_patterned_needle_in_haystack: ## Score definition exact arithmetic - correct reward weight 1.0: parsed = vf.extract_boxed_answer(trace.last_reply, strict=True); empty -> 0.0; expec (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
