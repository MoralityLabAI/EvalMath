/- UGCS-ENV-1763 maziyar_openmed_clinicalguidelines: weights [0.45, 0.20, 0.20, 0.15] sum1 weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
