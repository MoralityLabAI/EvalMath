/- UGCS-ENV-1797 maziyar_openmed_umls: weights [0.70, 0.10, 0.15, 0.05] unnormalized weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
