/- UGCS-ENV-1087 annie/genetic-algorithm-evolution-simulator: annie/genetic-algorithm-evolution-simulator: reward weights complete.25 technical.25 depth.20 practical.15 critical.15; completeness sigmoid z clip ratio-0.4/0.15 return1/(1+exp(-z)) Float staged kernel slow examples omitted other check funcs quoted source fetched. -/
def sigmoid_float (z : Float) : Float := 1.0 / (1.0 + Float.exp (-z))
def complete_float (ratio : Float) : Float :=
 let z := (ratio - 0.4) / 0.15;
 let zc := if z < -20.0 then -20.0 else if z > 20.0 then 20.0 else z;
 sigmoid_float zc
