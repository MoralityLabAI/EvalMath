/- UGCS-ENV-1588 javier_dna_genetics: weights [1.0, 0.5, 0.4, 0.4, 0.3] unnormalized weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
