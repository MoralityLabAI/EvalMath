/- UGCS-ENV-1046 abhayshakya/geo-distance: abhayshakya/geo-distance: score rel<=full1 rel>=zero0 else log(zero/rel)/log(zero/full) defaults full0.01 zero0.5 guessNone0 Float staged kernel slow examples omitted. -/
def score_float (rel full zero : Float) : Float :=
 if rel <= full then 1.0 else if rel >= zero then 0.0
 else Float.log (zero/rel) / Float.log (zero/full)