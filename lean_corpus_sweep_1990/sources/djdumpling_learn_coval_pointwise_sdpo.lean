/- UGCS-ENV-187 djdumpling/learn-coval-pointwise-sdpo: parse_pointwise_score SCORE_PARSER XML score; parsed empty ->0.0; float ValueError ->0.0; return min(100.0,max(0.0,numeric)) clamp [0,100];
   rupo cached/judge opaque. Basis points x10000 Int valbp [0,10000]. -/
def score_bp (valbp : Int) (empty parseErr : Bool) : Int :=
  if empty || parseErr then 0 else let v := if valbp < 0 then 0 else valbp; if v > 10000 then 10000 else v
example : score_bp 8000 false false = 8000 := by decide
example : score_bp 12000 false false = 10000 := by decide
example : score_bp 0 true false = 0 := by decide
def reward_bp (v : Int) (e p : Bool) : Int := score_bp v e p
example : reward_bp 5000 false true = 0 := by decide
