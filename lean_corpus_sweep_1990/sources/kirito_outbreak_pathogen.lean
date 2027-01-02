/- UGCS-ENV-1671 kirito/outbreak-pathogen: reward win gate 0.9+0.1*turns_left/max_turns continuous bp Int ratio; loss0.
   Basis points x10000 Int win turns max. -/
def k_bp (win:Bool) (turns mx : Int) : Int :=
 if !win then 0 else 9000 + (1000 * turns) / mx
example : k_bp true 0 10 = 9000 := by decide
example : k_bp true 5 10 = 9500 := by decide
example : k_bp true 10 10 = 10000 := by decide
example : k_bp false 5 10 = 0 := by decide
def reward_bp (w:Bool) (t m : Int) : Int := k_bp w t m
example : reward_bp true 1 2 = 9500 := by decide
