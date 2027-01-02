/- UGCS-ENV-1348 crescentic_osmosis_tool_call_repair: weights [0.2, 0.4, 0.4] sum1 weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
