/- UGCS-ENV-2200 tonyteo_prompt_engineering_contest: weights [0.4, 0.35, 0.25] sum1 weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
