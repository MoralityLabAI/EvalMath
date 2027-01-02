/- UGCS-ENV-1231 arcee_ai_bfcl_v4_web_search: weights [0.7, 0.3] unnormalized weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
