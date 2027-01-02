/- UGCS-ENV-1482 fredrik_talent_aml_alert_triage: weights [1.0, 0.1, 0.0, 0.0, 0.0, 0.0] unnormalized weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
