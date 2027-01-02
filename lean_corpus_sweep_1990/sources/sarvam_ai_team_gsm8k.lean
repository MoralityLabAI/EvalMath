/- UGCS-ENV-402 sarvam_ai_team_gsm8k: ## Score definition exact arithmetic  Per episode reward = `correct_answer(completion, answer)` exactly as coded (gsm8k/gsm8k.py:55-64):  -  (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
