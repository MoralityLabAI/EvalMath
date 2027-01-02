/- UGCS-ENV-640 omar_medphysbench_kq: ## Score definition exact arithmetic  Episode reward = correct_answer_reward * 1.0 (+ format_reward * format_r (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
