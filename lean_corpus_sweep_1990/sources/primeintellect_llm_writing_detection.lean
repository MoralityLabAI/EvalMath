/- UGCS-ENV-417 primeintellect_llm_writing_detection: ## Score definition exact arithmetic Style rewards return 1.0+penalty: emoji penalty=-0.2 if emoji_density_score(text)==0.0 else 0 (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
