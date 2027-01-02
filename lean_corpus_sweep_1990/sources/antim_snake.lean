/- UGCS-ENV-1094 antim/snake: apple_reward_func returns float(apples_eaten) unbounded count channel weight cited; raw count Int not bp-scaled.
   Basis points note raw count. -/
def reward_bp (apples : Int) : Int := apples
example : reward_bp 3 = 3 := by decide
example : reward_bp 0 = 0 := by decide
def apple_count : Int := 5
example : apple_count = 5 := by decide
