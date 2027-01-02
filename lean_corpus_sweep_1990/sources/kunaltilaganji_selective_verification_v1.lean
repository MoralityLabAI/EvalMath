/- UGCS-ENV-1684 kunaltilaganji/selective-verification-v1: kunaltilaganji/selective-verification-v1: Brier r=1-(p-y)^2 exact Int; Log r=1-ln(clip(p eps1))/ln(eps) corrected Float staged; abstain flat a default0.80 q (1+sqrt(4a-3))/2 Float staged kernel slow examples omitted. -/
def log_r_float (p eps : Float) : Float :=
 let c := if p < eps then eps else if p > 1.0 then 1.0 else p;
 1.0 - Float.log c / Float.log eps
def q_float (a : Float) : Float := (1.0 + Float.sqrt (4.0*a - 3.0)) / 2.0
