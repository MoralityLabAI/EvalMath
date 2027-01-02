/- UGCS-ENV-1041 13point5/ascii-align: alignment_reward columns/span/stack/density formula quoted 180-203 Int bp floors;
   score=(0.7*column_score+0.3*span_score)*stack_penalty*column_density_penalty clamp [0,1]. -/
def col_bp (u e : Int) : Int :=
 let d := if e<=1 then 1 else e-1;
 let r := ((u-1)*10000)/d;
 if r<0 then 0 else if r>10000 then 10000 else r
example : col_bp 5 5 = 10000 := by decide
example : col_bp 1 5 = 0 := by decide
def span_bp (hs w e : Int) : Int :=
 let tgt := if e>=3 then 2200 else 1200;
 let ns := (hs*10000)/(if w<=1 then 1 else w-1);
 let r := (ns*10000)/tgt;
 if r>10000 then 10000 else r
example : span_bp 10 11 3 = 10000 := by decide
def stack_bp (u lc bc : Int) : Int :=
 if u==1 then 0 else
 let dom := (lc*10000)/bc;
 if dom>=8500 && bc>=4 then 7500 else 10000
example : stack_bp 1 0 4 = 0 := by decide
example : stack_bp 2 9 10 = 7500 := by decide
example : stack_bp 2 1 10 = 10000 := by decide
def dens_bp (dbpc bc u : Int) : Int :=
 let bpc := (bc*10000)/u;
 let d := if bpc<=0 then 1 else bpc;
 let r := (dbpc*10000)/d;
 if r>10000 then 10000 else r
example : dens_bp 10000 10 10 = 10000 := by decide
def reward_bp (c s st d : Int) : Int :=
 let w := ((7000*c)/10000 + (3000*s)/10000);
 let w2 := (w*st)/10000;
 let w3 := (w2*d)/10000;
 if w3<0 then 0 else if w3>10000 then 10000 else w3
example : reward_bp 10000 10000 10000 10000 = 10000 := by decide
example : reward_bp 5000 5000 10000 10000 = 5000 := by decide
example : reward_bp 10000 10000 7500 10000 = 7500 := by decide
