/- UGCS-ENV-1070 albertklorer/blackjack: episode state reward cumulative per env_response increments valid bet +0.1 natural payout 1.5*bet etc signed sum bp weight1.
   Basis points x10000 Int sumBp increments cited. -/
def reward_bp (sumBp : Int) : Int := sumBp
example : reward_bp 1000 = 1000 := by decide
example : reward_bp (-500) = -500 := by decide
def inc_bet_bp : Int := 1000
example : inc_bet_bp = 1000 := by decide
