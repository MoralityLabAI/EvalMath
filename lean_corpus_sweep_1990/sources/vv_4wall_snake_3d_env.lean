/- UGCS-ENV-2261 vv-4wall/snake-3d-env: episode reward 1.0*apples_eaten unbounded count +0.2 format bool; bp apples*10000 plus2000 format exact Int.
   Basis points x10000 Int apples f. -/
def reward_bp (apples : Int) (f : Bool) : Int := apples*10000 + (if f then 2000 else 0)
example : reward_bp 1 true = 12000 := by decide
example : reward_bp 0 false = 0 := by decide
example : reward_bp 2 true = 22000 := by decide
def apples_count : Int := 3
example : apples_count = 3 := by decide
