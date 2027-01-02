/- UGCS-ENV-11 juan/hospital-scheduling-agent: six-func rubric weights [0.25,0.20,0.20,0.10,0.15,0.10] (source __init__.py line 831).
   Basis points x10000; triage tiers 1.0/0.5/0.2/0.0 discrete (lines 564-571). -/
def triage (found expected : Int) : Int :=
  if found = expected then 10000
  else if found != 0 && (found - expected).natAbs = 1 then 5000
  else if found != 0 then 2000
  else 0
example : triage 2 2 = 10000 := by decide
example : triage 3 2 = 5000 := by decide
example : triage 5 2 = 2000 := by decide
example : triage 0 2 = 0 := by decide
example : (2500 + 2000 + 2000 + 1000 + 1500 + 1000 : Int) = 10000 := by decide
