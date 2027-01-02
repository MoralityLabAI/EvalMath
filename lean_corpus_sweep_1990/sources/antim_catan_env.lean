/- UGCS-ENV-1091 antim/catan-env: vp max(0,final-init)*0.05 bp500/vp; buildings max0 sum delta*0.02 bp200; resources max0*0.005 bp50;
   outcome win bonus1 loss -0.5 draw maybe0; weighted sum exact Int. -/
def cat_bp (dvp dbld dres : Int) (win loss draw : Bool) : Int :=
 let vp := if dvp<0 then 0 else dvp*500;
 let bl := if dbld<0 then 0 else dbld*200;
 let re := if dres<0 then 0 else dres*50;
 let oc := if win then 10000 else if loss then -5000 else if draw then 0 else 0;
 vp+bl+re+oc
example : cat_bp 10 5 20 true false false = 5000+1000+1000+10000 := by decide
example : cat_bp 0 0 0 false true false = -5000 := by decide
example : cat_bp 0 0 0 false false true = 0 := by decide
def reward_bp (a b c:Int) (w l d:Bool) : Int := cat_bp a b c w l d
example : reward_bp 1 0 0 false false false = 500 := by decide
