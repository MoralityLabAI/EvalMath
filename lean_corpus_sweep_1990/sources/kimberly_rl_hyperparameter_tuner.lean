/- UGCS-ENV-1666 kimberly_rl_hyperparameter_tuner: weights [0.20,0.25,0.25,0.15,0.15] unnormalized weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
