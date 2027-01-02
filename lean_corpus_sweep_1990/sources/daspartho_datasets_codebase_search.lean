/- UGCS-ENV-1372 daspartho/datasets-codebase-search: weights correct0.8 efficiency0.1 grounding0.1; correct judge yes bool8000bp;
   efficiency tiers turns<=2 1 >=max0 else (max-turns)/(max-min) bp; grounding substring frac hits/total bp; weighted sum max10000 floors. -/
def eff_bp (turns mx mn : Int) : Int :=
 if turns<=2 then 10000 else if turns>=mx then 0 else ((mx-turns)*10000)/(mx-mn)
example : eff_bp 1 30 2 = 10000 := by decide
example : eff_bp 30 30 2 = 0 := by decide
example : eff_bp 10 30 2 = 7142 := by decide
def gr_bp (hits total : Int) : Int := if total<=0 then 0 else (hits*10000)/total
example : gr_bp 5 10 = 5000 := by decide
example : gr_bp 0 10 = 0 := by decide
def reward_bp (cor : Bool) (turns mx mn hits total : Int) : Int :=
 let c := if cor then 8000 else 0;
 let e := (1000 * eff_bp turns mx mn)/10000;
 let g := (1000 * gr_bp hits total)/10000;
 c+e+g
example : reward_bp true 1 30 2 5 10 = 9500 := by decide
example : reward_bp false 30 30 2 0 10 = 0 := by decide
example : reward_bp true 10 30 2 5 10 = 8000+714+500 := by decide
