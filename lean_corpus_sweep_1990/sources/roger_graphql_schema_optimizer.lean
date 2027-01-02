/- UGCS-ENV-2003 roger_graphql_schema_optimizer: weights [0.20,0.05,0.15,0.15,0.10,0.10,0.25] unnormalized weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
