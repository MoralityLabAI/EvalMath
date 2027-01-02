/- UGCS-ENV-368 irfanjamil/harvey-lab-classic: HarveyLabScorer score_rollout return float(reward)*weight1 reward=passed/(len(results)-skipped) fraction [0,1].
   Basis points x10000 Int passed denom. -/
def hl_bp (passed denom : Int) : Int := if denom <= 0 then 0 else (passed * 10000) / denom
example : hl_bp 5 10 = 5000 := by decide
example : hl_bp 3 4 = 7500 := by decide
example : hl_bp 0 5 = 0 := by decide
example : hl_bp 5 0 = 0 := by decide
def reward_bp (p d : Int) : Int := hl_bp p d
example : reward_bp 1 2 = 5000 := by decide
