/- UGCS-ENV-1593 jbarnes850_research_hypothesis_analysis: ## Score definition exact arithmetic Constants (bayes.py): M binary/exact weight1 bool channel branches cited analysis.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
