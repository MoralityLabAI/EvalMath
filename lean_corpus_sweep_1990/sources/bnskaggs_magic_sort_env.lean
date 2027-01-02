/- UGCS-ENV-1276 bnskaggs_magic_sort_env: component-sum wrapper staged; reward sums components values cited external internals opaque kernel slow examples omitted. -/
def comp_sum_float (cs : List Float) : Float := cs.foldl (fun acc x => acc + x) 0.0
