/- UGCS-ENV-2078 socaitcy_fitness_meal_planner: weights [0.0, 0.40, 0.15, 0.15, 0.30] unnormalized weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
