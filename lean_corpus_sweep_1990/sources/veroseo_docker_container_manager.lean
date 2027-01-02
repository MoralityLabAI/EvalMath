/- UGCS-ENV-42 veroseo/docker-container-manager: rubric weights [0.35,0.15,0.20,0.30] (source __init__.py line 296).
   Basis points x10000; keyword hits/len line 206; accuracy overlap/ref*1.5 cap line 278 (2/3 overlap -> 1.0). -/
def kw_bp (hits n : Int) : Int := hits * 10000 / n
example : kw_bp 8 8 = 10000 := by decide
example : kw_bp 4 8 = 5000 := by decide
def acc_bp (overlap ref : Int) : Int :=
  let s := overlap * 15000 / ref;
  if s > 10000 then 10000 else s
example : acc_bp 2 3 = 10000 := by decide
example : acc_bp 1 3 = 5000 := by decide
example : (3500 + 1500 + 2000 + 3000 : Int) = 10000 := by decide
