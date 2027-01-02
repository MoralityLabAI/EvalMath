/- UGCS-ENV-2202 tonyteo_rlhf_preference: weights [0.5, 0.3, 0.2] sum1 weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
