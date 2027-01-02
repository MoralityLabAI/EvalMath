/- UGCS-ENV-1092 antim/flappybird: R=2.0*P+0.2*S+0.2*F weights add_reward 2.0/0.2/0.2; P pipes passed count unbounded;
   S survival accumulated bp; F format bool. Exact Int contributions bp. -/
def fb_bp (pipes : Int) (sbp : Int) (f : Bool) : Int :=
 pipes*20000 + (2000*sbp)/10000 + (if f then 2000 else 0)
example : fb_bp 1 10000 true = 24000 := by decide
example : fb_bp 0 0 false = 0 := by decide
example : fb_bp 2 5000 true = 43000 := by decide
def reward_bp (p:Int) (s:Int) (f:Bool) : Int := fb_bp p s f
example : reward_bp 0 10000 false = 2000 := by decide
