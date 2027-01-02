/- UGCS-ENV-1462 evely_geospatial_path_planning: weights [0.25,0.20,0.15,0.12,0.10,0.10,0.08] unnormalized weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
