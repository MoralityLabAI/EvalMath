/- UGCS-ENV-1700 layterz/game-of-life: weights correctness1 validity0.5 char-diff decay and grid validity staged weighted wrapper kernel slow examples omitted. -/
def weighted_sum_float (wgt cs : List Float) : Float :=
 (wgt.zip cs).foldl (fun acc p => acc + p.1 * p.2) 0.0
