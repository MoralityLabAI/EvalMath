/- UGCS-ENV-1052 afzal0/au-bas-reconciliation-v1: weights bas_correct0.6 bool all four labels exact fault_audit F1 0.4 tp claimed actual;
   F1 standard harmonic precision/recall bp; weighted sum max10000 bp. -/
def f1_bp (tp claimed actual : Int) : Int :=
 let p := if claimed<=0 then 0 else (tp*10000)/claimed;
 let r := if actual<=0 then 0 else (tp*10000)/actual;
 if p+r<=0 then 0 else (2*p*r)/(p+r)
example : f1_bp 10 10 10 = 10000 := by decide
example : f1_bp 5 10 10 = 5000 := by decide
example : f1_bp 0 5 5 = 0 := by decide
def reward_bp (bas:Bool) (tp c a : Int) : Int := (if bas then 6000 else 0) + (4000 * f1_bp tp c a)/10000
example : reward_bp true 10 10 10 = 10000 := by decide
example : reward_bp true 5 10 10 = 8000 := by decide
example : reward_bp false 10 10 10 = 4000 := by decide
