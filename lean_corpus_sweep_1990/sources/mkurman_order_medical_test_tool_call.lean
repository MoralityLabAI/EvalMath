/- UGCS-ENV-1824 mkurman_order_medical_test_tool_call: weights [0.45,0.15,0.20,0.10,0.05,0.05] sum1 weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
