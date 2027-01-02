/- UGCS-ENV-1236 ascl1u/deceptive-hanabi: norm score/max base; life<=0 -0.5; win threshold +0.5 elif>=10 +0.2; good +0.02 each bad -0.05 bombs hints +0.005 invalid -0.01 staged Float component sums kernel slow examples omitted branches cited. -/
def hanabi_float (norm : Float) (lifeLe0 : Bool) (winBonus partialBonus : Bool) (good bad bombs hints invalid : Int) : Float :=
 let base := if lifeLe0 then -0.5 else norm;
 let b := if winBonus then base + 0.5 else if partialBonus then base + 0.2 else base;
 b + 0.02*(Int.toFloat good) - 0.05*(Int.toFloat bad) + 0.005*(Int.toFloat hints) - 0.01*(Int.toFloat invalid)
