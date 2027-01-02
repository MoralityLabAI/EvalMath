/- UGCS-ENV-2192 tonyteo_data_viz_critique: weights [0.25, 0.40, 0.35] sum1 weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
