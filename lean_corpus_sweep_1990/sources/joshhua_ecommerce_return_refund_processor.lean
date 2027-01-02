/- UGCS-ENV-1642 joshhua_ecommerce_return_refund_processor: weights [1.0,0.8,0.5,0.4,0.4,0.5,0.3,0.6] unnormalized weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
