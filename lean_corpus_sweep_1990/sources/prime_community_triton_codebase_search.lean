/- UGCS-ENV-1030 prime_community_triton_codebase_search: ## Score definition exact arithmetic  Verifier type: LLM-as-judge (JudgeRubric d binary verify/judge/exact bool channel weight1; opaque internals cited.
   Basis points x10000 Int bool ok. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
