/- UGCS-ENV-25 sapapa/secure-coding-challenge: rubric weights [0.30,0.10,0.20,0.25,0.15] (source __init__.py line 937).
   Basis points x10000; vuln tiers section 1.0 / body 0.5 / none 0.0 lines 772-776; fix components lines 838-874. -/
def vuln_bp (inSection inBody : Bool) : Int := if inSection then 10000 else if inBody then 5000 else 0
example : vuln_bp true true = 10000 := by decide
example : vuln_bp false true = 5000 := by decide
example : vuln_bp false false = 0 := by decide
def fix_bp (sec cb pat lines5 : Bool) : Int :=
  let s := (if sec then 3000 else 0) + (if cb then 2000 else 0) + (if pat then 3000 else 0) + (if lines5 then 2000 else 0);
  if s > 10000 then 10000 else s
example : fix_bp true true true true = 10000 := by decide
example : fix_bp true false false false = 3000 := by decide
example : (3000 + 1000 + 2000 + 2500 + 1500 : Int) = 10000 := by decide
