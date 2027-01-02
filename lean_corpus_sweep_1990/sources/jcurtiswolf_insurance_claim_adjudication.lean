/- UGCS-ENV-1600 jcurtiswolf_insurance_claim_adjudication: weights [0.8, 0.2] sum1 weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
