/- UGCS-ENV-2028 sandrab_cellular_automata_designer: weights [0.25,0.20,0.15,0.15,0.15,0.10] unnormalized weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
