/- UGCS-ENV-665 sgzsh269_fingpt_sentiment: ## Score definition exact arithmetic rubric = vf.Rubric(funcs=[correct_sentiment_reward_func, parser.get_forma (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
