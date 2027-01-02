/- UGCS-ENV-433 prime_community_nyt_connections: ## Score definition exact arithmetic  Episode reward = success*1.0 + efficiency*0.3 + progress*0.2 + format*0.1; success binary al (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
