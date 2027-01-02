/- UGCS-ENV-1950 periastra_labs_periastra_grid_emt_rlvr: weights [1.0, 0.0] sum1 weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
