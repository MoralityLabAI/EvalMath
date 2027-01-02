/- UGCS-ENV-352 summer_winter_98379_hidden_keyword_ifeval_mini: ## Score definition exact arithmetic  visible_score(text, info) :109-126: - `sentences = [s for s in re.split(r"[.!?]+", text.strip()) if s.strip()]`  (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
