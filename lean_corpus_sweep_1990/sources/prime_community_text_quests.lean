/- UGCS-ENV-435 prime_community_text_quests: ## Score definition exact arithmetic  Default episode reward = progress_reward*1.0 = game_progress/100.0 in [0,1] continuous perce (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
