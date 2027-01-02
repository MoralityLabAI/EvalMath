/- UGCS-ENV-1464 eyuael_traffic_environment: component-sum wrapper staged; reward sums components values cited external internals opaque kernel slow examples omitted. -/
def comp_sum_float (cs : List Float) : Float := cs.foldl (fun acc x => acc + x) 0.0
