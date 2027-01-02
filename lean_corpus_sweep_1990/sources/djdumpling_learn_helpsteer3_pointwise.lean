/- UGCS-ENV-189 djdumpling/learn-helpsteer3-pointwise: pointwise_target_score_reward max(0.0,1.0 - abs(predicted-target)/100.0);
   predicted parse_pointwise_score clamp [0,100] bp; target metadata default0. Basis points x10000 Int. -/
def pw_bp (predbp targetbp : Int) : Int :=
  let d := if predbp > targetbp then predbp - targetbp else targetbp - predbp;
  let r := 10000 - d / 100;
  if r < 0 then 0 else r
example : pw_bp 8000 8000 = 10000 := by decide
example : pw_bp 9000 8000 = 9990 := by decide
example : pw_bp 0 10000 = 9900 := by decide
def reward_bp (p t : Int) : Int := pw_bp p t
example : reward_bp 8000 10000 = 9980 := by decide
