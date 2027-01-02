/- UGCS-ENV-1044 1999-labs/curator: rollout-stage rewards intruders weight0.7 theme weight0.3;
   intruders jaccard |pred&gold|/|pred|gold|; theme judge A1 B0.5 C0 tiers; R=0.7*jac+0.3*theme v1 scoring reward+=value*weight scoring_utils.py:102-103 bp weighted sum max10000. -/
def jac_bp (inter union : Int) : Int := if union <= 0 then 0 else (inter * 10000) / union
example : jac_bp 2 4 = 5000 := by decide
example : jac_bp 4 4 = 10000 := by decide
example : jac_bp 0 4 = 0 := by decide
def theme_bp (tier : Int) : Int := if tier == 0 then 10000 else if tier == 1 then 5000 else 0
example : theme_bp 0 = 10000 := by decide
example : theme_bp 1 = 5000 := by decide
example : theme_bp 2 = 0 := by decide
def reward_bp (inter union tier : Int) : Int := (7000 * jac_bp inter union) / 10000 + (3000 * theme_bp tier) / 10000
example : reward_bp 4 4 0 = 10000 := by decide
example : reward_bp 2 4 1 = 5000 := by decide
example : reward_bp 0 4 2 = 0 := by decide
