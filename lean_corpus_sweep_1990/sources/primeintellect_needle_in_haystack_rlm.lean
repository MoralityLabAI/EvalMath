/- UGCS-ENV-520 primeintellect/needle-in-haystack-rlm: headline partial_match_reward weight1 len(found)/len(expected) fraction bp; exact weight0 excluded.
   Basis points x10000 Int found expected. -/
def n_bp (found exp : Int) : Int := if exp <= 0 then 0 else (found * 10000) / exp
example : n_bp 3 4 = 7500 := by decide
example : n_bp 4 4 = 10000 := by decide
example : n_bp 0 4 = 0 := by decide
def reward_bp (f e : Int) : Int := n_bp f e
example : reward_bp 1 2 = 5000 := by decide
