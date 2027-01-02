/- UGCS-ENV-1813 melis_crypto_protocol_analyzer: weights [1.5,1.5,1.5,1.5,0.8,1.0,0.5] unnormalized weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
