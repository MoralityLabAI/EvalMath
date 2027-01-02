/- UGCS-ENV-197 adtygan/misguided-attn: total_score sum weight*(1.0 if result met else0.0) over criteria weights default [1.0]*n;
   reward clipped max(0.0,min(1.0,total_score)) unnormalized weighted sum can exceed1 clipped. Basis points x10000 Int wmetSumBp. -/
def weighted_bp (wmetSumBp : Int) : Int :=
  let v := if wmetSumBp < 0 then 0 else wmetSumBp;
  if v > 10000 then 10000 else v
example : weighted_bp 10000 = 10000 := by decide
example : weighted_bp 15000 = 10000 := by decide
example : weighted_bp 5000 = 5000 := by decide
def reward_bp (x : Int) : Int := weighted_bp x
example : reward_bp 0 = 0 := by decide
