/- UGCS-ENV-265 jcurtiswolf_latent_two_hop_reasoning: ## Score definition exact arithmetic  reward = 1.0 * graded_fact(...) through Rubric.score_rollout reward=sum(reward_i*weight_i) (verifiers==0.1.14 ru (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
