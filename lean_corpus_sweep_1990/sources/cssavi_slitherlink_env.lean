/- UGCS-ENV-81 cssavi/slitherlink-env: weights [1.0,-0.02,-0.02,-0.002,0.0]; reward = 1.0*solved + -0.02*invalid -0.02*noop -0.002*turns +0*osc, no clamp negatives.
   Basis points x10000 => per invalid -200bp, per noop -200bp, per turn -20bp. -/
def rew_bp (solved : Bool) (inv noop turns : Int) : Int :=
  (if solved then 10000 else 0) - 200 * inv - 200 * noop - 20 * turns
example : rew_bp true 0 0 0 = 10000 := by decide
example : rew_bp true 1 0 5 = 9700 := by decide
example : rew_bp false 3 2 10 = -1200 := by decide
