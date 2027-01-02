/- UGCS-ENV-43 arasaki/leetcode-solver: rubric weights [0.6,0.2,0.2] (source leetcode_solver/__init__.py line 778).
   Basis points x10000; correctness binary whole-suite exit0+marker line 596; quality/completeness component caps lines 680,730. -/
def correctness_bp (exit0 marker : Bool) : Int := if exit0 && marker then 10000 else 0
example : correctness_bp true true = 10000 := by decide
example : correctness_bp true false = 0 := by decide
def quality_bp (a b c d e : Int) : Int :=
  let s := a + b + c + d + e;
  if s > 10000 then 10000 else s
example : quality_bp 3000 2000 2000 1500 1500 = 10000 := by decide
example : quality_bp 3000 0 0 0 0 = 3000 := by decide
example : (6000 + 2000 + 2000 : Int) = 10000 := by decide
