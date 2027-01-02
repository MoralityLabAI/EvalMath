/- UGCS-ENV-431 prime_community_llm_writer_negative_style: ## Score definition exact arithmetic  Verifier type: LLM-as-judge per rule (judge_prompt = rule text asking yes/no AI-writing sign (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
