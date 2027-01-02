/- UGCS-ENV-636 narcolepticchicken_market_structure_schema_discipline: ## Score definition exact arithmetic  reward_valid_json :207-209: `return 1.0 if extract_json(last_text(comple (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
