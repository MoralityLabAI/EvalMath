/- UGCS-ENV-1279 bobbi_tropical_cyclone_forecasting: weights [0.5, 0.2, 0.1, 0.1, 0.1] sum1 weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
