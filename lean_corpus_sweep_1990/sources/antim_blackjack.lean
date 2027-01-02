/- UGCS-ENV-1090 antim/blackjack: _win_reward_func won1 draw total REWARD_DRAW0.5 else0 discrete tiers weight1.
   Basis points x10000 Int won draw. -/
def w_bp (won draw:Bool):Int := if won then 10000 else if draw then 5000 else 0
example : w_bp true false = 10000 := by decide
example : w_bp false true = 5000 := by decide
example : w_bp false false = 0 := by decide
def reward_bp (w d:Bool):Int := w_bp w d
example : reward_bp false true = 5000 := by decide
