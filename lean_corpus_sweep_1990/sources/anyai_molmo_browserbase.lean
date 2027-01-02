/- UGCS-ENV-209 anyai/molmo-browserbase: judge_task_completion weight1.0 judge yes binary 1 else0.
   Basis points x10000 Int bool yes. -/
def j_bp (yes : Bool) : Int := if yes then 10000 else 0
example : j_bp true = 10000 := by decide
example : j_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := j_bp b
example : reward_bp false = 0 := by decide
