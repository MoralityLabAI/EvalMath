/- UGCS-ENV-2204 tonyteo_smart_contract_audit: weights [0.4, 0.35, 0.25] sum1 weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
