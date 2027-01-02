/- UGCS-ENV-2227 ulrick_bl_reranker_vl: weights [0.6, 0.2, 0.2] sum1 weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
