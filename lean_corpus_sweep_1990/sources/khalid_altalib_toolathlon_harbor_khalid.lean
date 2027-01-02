/- UGCS-ENV-809 khalid_altalib_toolathlon_harbor_khalid: ## Score definition exact arithmetic - Binary per task: reward.txt = 1 iff evaluation_main (binary/exact channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
