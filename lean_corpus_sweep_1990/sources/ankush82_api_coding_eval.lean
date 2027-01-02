/- UGCS-ENV-69 ankush82/api-coding-eval: reward float(passed)/total if total>0 else 0.0; passed count PASSED tokens, total PASSED|FAILED|ERROR pytest stdout;
   early zeros no code block etc. Basis points x10000. -/
def frac_bp (p t : Int) : Int := if t <= 0 then 0 else p * 10000 / t
example : frac_bp 3 4 = 7500 := by decide
example : frac_bp 0 0 = 0 := by decide
example : frac_bp 4 4 = 10000 := by decide
