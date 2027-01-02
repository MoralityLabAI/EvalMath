/- UGCS-ENV-17 pronul/quoridor-path-blocking: rubric weights [0.25,0.25,0.20,0.15,0.15] (source __init__.py line 421).
   Basis points x10000; move_format tiers 1.0/0.5/0.0 lines 248-255; path_calculation 0.33+0.33+0.34 lines 307-320. -/
def move_format (hasMarker : Bool) (regexOk : Bool) : Int :=
  if hasMarker then (if regexOk then 10000 else 5000) else 0
example : move_format true true = 10000 := by decide
example : move_format true false = 5000 := by decide
example : move_format false false = 0 := by decide
def path_calc_bp (p1 p2 adv : Bool) : Int :=
  (if p1 then 3300 else 0) + (if p2 then 3300 else 0) + (if adv then 3400 else 0)
example : path_calc_bp true true true = 10000 := by decide
example : path_calc_bp true false false = 3300 := by decide
example : (2500 + 2500 + 2000 + 1500 + 1500 : Int) = 10000 := by decide
