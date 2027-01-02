/- UGCS-ENV-1577 jackson_unit_test_gen: weights [0.15, 0.25, 0.30, 0.20, 0.10] sum1 weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
