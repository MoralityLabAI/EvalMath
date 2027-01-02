/- UGCS-ENV-86 andrewmead/unslop-dpo-reward: bradley_terry_reward unparseable/missing scores -> INVALID_BT_REWARD = -5.0 constant (unslop_dpo_reward.py:12);
   else reward = log sigma(preferred_score - dispreferred_score) in (-inf,0] numerically stable _log_sigmoid (Float exp not kernel-reduced here; sign monotone in margin).
   Basis points x10000 allow negatives. -/
def invalid_bp : Int := -50000
example : invalid_bp = -50000 := by decide
