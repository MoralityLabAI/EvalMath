/- UGCS-ENV-2143 sweetisland_luetin_tanakh_gematria_resonance: weights [0.5, 0.25, 0.15, 0.1] sum1 weighted-sum wrapper staged component internals cited external opaque kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
