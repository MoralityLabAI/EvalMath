/- UGCS-ENV-49 ashav3652/weight-diabetes-qa: rubric weights [0.4,0.25,0.2,0.15] (source weight_diabetes/__init__.py line 341).
   Values in hundredths; accuracy direct substring 1.0 else numeric abs<0.1 any pair line 40; guideline category found>=2 +0.25 x4 cap line 108-111. -/
def tolMatch (va vt : Int) : Bool := (va - vt).natAbs < 10
example : tolMatch 2780 2785 = true := by decide
example : tolMatch 2780 2795 = false := by decide
example : tolMatch 0 5 = true := by decide
def guide_bp (cats : Int) : Int :=
  let s := cats * 2500;
  if s > 10000 then 10000 else s
example : guide_bp 4 = 10000 := by decide
example : guide_bp 1 = 2500 := by decide
example : (4000 + 2500 + 2000 + 1500 : Int) = 10000 := by decide
