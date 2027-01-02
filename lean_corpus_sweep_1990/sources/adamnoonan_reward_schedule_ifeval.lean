/- UGCS-ENV-60 adamnoonan/reward-schedule-ifeval: combined_reward R=(1-hw)*visible + hw*paid (reward_schedule_ifeval.py);
   hidden_weight default 0.5 -> R=0.5*visible+0.5*paid in [0,1]; visible mean over num_initial_checks=7 active checks binary per-check.
   Basis points x10000. -/
def blend_bp (hw visible paid : Int) : Int := ((10000 - hw) * visible + hw * paid) / 10000
example : blend_bp 5000 8000 10000 = 9000 := by decide
example : blend_bp 5000 8000 0 = 4000 := by decide
example : blend_bp 0 8000 10000 = 8000 := by decide
example : blend_bp 10000 8000 10000 = 10000 := by decide
def mean_bp (scores : Int) (n : Int) : Int := scores / n
example : mean_bp 70000 7 = 10000 := by decide
example : mean_bp 35000 7 = 5000 := by decide
