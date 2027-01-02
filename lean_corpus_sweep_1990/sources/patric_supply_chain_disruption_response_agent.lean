/- UGCS-ENV-1942 patric_supply_chain_disruption_response_agent: weights [0.20,0.25,0.20,0.20,0.15] unnormalized weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
