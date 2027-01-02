/- UGCS-ENV-1513 harleycooper_riggs1890_lexgym: weights [1.0,0,0,0,0,0] sum1 weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
