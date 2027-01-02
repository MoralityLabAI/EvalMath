/- UGCS-ENV-40 somol/api-caller: rubric weights [0.25,0.20,0.20,0.20,0.15] (source __init__.py line 501).
   Basis points x10000; url partial base 0.5 + 0.5*param overlap lines 347-356; header per-key 1.0 exact /0.3 wrong normalized line 399. -/
def url_bp (exact baseEq : Bool) (overlap total : Int) : Int :=
  if exact then 10000
  else
    let s := (if baseEq then 5000 else 0) + (if baseEq && total > 0 then 5000 * overlap / total else 0);
    if s > 10000 then 10000 else s
example : url_bp true true 0 0 = 10000 := by decide
example : url_bp false true 2 4 = 7500 := by decide
example : url_bp false false 0 4 = 0 := by decide
def header_bp (exact wrong n : Int) : Int :=
  let s := exact * 10000 + wrong * 3000;
  let r := s / n;
  if r > 10000 then 10000 else r
example : header_bp 2 0 2 = 10000 := by decide
example : header_bp 1 1 2 = 6500 := by decide
example : header_bp 0 2 2 = 3000 := by decide
example : (2500 + 2000 + 2000 + 2000 + 1500 : Int) = 10000 := by decide
