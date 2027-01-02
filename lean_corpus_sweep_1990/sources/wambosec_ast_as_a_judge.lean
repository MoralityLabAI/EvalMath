/- UGCS-ENV-2264 wambosec_ast_as_a_judge: weights [0.9, 0.1] sum1 weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
