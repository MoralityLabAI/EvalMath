/- UGCS-ENV-22 stell/inventory-warehouse-agent: rubric weights [0.40,0.25,0.20,0.15] (source __init__.py line 671).
   Basis points x10000; numerical tolerance av>0 abs(av-rv)/av<0.05 line 541; zeros unmatchable quirk. -/
def tolMatch (av rv : Int) : Bool := av > 0 && (av - rv).natAbs * 10000 < av * 500
example : tolMatch 10000 10400 = true := by decide
example : tolMatch 10000 10600 = false := by decide
example : tolMatch 0 5000 = false := by decide
def numscore_bp (m n : Int) : Int :=
  let s := if n > 0 then m * 10000 / n else 0;
  if s > 10000 then 10000 else s
example : numscore_bp 3 4 = 7500 := by decide
example : (4000 + 2500 + 2000 + 1500 : Int) = 10000 := by decide
