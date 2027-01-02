/- UGCS-ENV-631 moralitylab_storyworld_constitution: ## Score definition exact arithmetic Default reward R = 1.0 * exact_option_match + 0.0*(all metric funcs) exac (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
