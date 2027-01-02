/- UGCS-ENV-12 everes/smart-city-traffic-light-controller: rubric weights [0.6,0.2,0.2] over dynamic/safety/completeness (source __init__.py lines 1085-1088).
   Basis points x10000. safety_check base 0.2 floor line 1066; completeness buckets lines 1075-1083. -/
def safety_bp (kwscore : Int) : Int :=
  let s := kwscore + 2000
  if s > 10000 then 10000 else if s < 0 then 0 else s
example : safety_bp 0 = 2000 := by decide
example : safety_bp 8000 = 10000 := by decide
example : safety_bp (-5000) = 0 := by decide
example : safety_bp 3000 = 5000 := by decide
def completeness_bp (wc : Int) : Int :=
  if wc > 500 then 10000 else if wc > 300 then 8000 else if wc > 150 then 6000 else if wc > 50 then 4000 else 2000
example : completeness_bp 501 = 10000 := by decide
example : completeness_bp 300 = 6000 := by decide
example : completeness_bp 50 = 2000 := by decide
example : completeness_bp 51 = 4000 := by decide
example : (6000 + 2000 + 2000 : Int) = 10000 := by decide
