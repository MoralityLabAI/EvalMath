/- UGCS-ENV-20 donal/causal-inference-experiment-design: rubric weights [0.35,0.40,0.25] (source __init__.py line 350).
   Values in basis points x10000; numerical tolerance abs(cn-n)/max(|n|,0.01)<0.05 line 240 (strict); n==0 unmatchable quirk. -/
def tolMatch (n cn : Int) : Bool := n != 0 && (cn - n).natAbs * 10000 < n * 500
example : tolMatch 10000 10400 = true := by decide
example : tolMatch 10000 10600 = false := by decide
example : tolMatch 0 0 = false := by decide
def numscore_bp (m t : Int) : Int :=
  let s := if t > 0 then m * 10000 / t else 0;
  if s > 10000 then 10000 else s
example : numscore_bp 4 4 = 10000 := by decide
example : numscore_bp 2 4 = 5000 := by decide
example : (3500 + 4000 + 2500 : Int) = 10000 := by decide
