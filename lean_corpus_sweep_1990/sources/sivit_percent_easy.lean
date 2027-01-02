/- UGCS-ENV-2068 sivit/percent-easy: shaped_number_reward isclose inclusive bool1 else 0.05+0.45*exp(-abs diff/scale scale max5 abs expected*0.1) exact Float staged kernel slow examples omitted. -/
def sivit_float (pred exp : Float) (isclose : Bool) : Float :=
 if isclose then 1.0
 else
  let scale := if 5.0 > (if exp < 0.0 then -exp else exp)*0.1 then 5.0 else (if exp < 0.0 then -exp else exp)*0.1;
  let d := if pred - exp < 0.0 then exp - pred else pred - exp;
  0.05 + 0.45 * Float.exp (-d / scale)
