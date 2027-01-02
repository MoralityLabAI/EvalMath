/- UGCS-ENV-1499 gustofied_email_to_cc_bcc: weights [0.40, 0.40, 0.10, 0.05, 0.05] unnormalized weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
