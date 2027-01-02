/- UGCS-ENV-51 cabezas/medical-knowledge-eval: rubric weights [0.6,0.4] (source medical_knowledge_eval/__init__.py line 154).
   Basis points x10000; accuracy found/(len(key_terms)*0.5) capped 1.0 line 95, structured +0.1 line 99, short <30 words x0.5 line 103;
   completeness word-overlap coverage line 133 with length-ratio penalties lines 137-140, round3 lines 105,142. -/
def acc_bp (found len : Int) : Int :=
  let r := found * 20000 / len;
  let r2 := if r > 10000 then 10000 else r;
  r2
example : acc_bp 10 10 = 10000 := by decide
example : acc_bp 5 10 = 10000 := by decide
example : acc_bp 2 10 = 4000 := by decide
def cov_bp (a b : Int) : Int := a * 10000 / b
example : cov_bp 5 10 = 5000 := by decide
example : (6000 + 4000 : Int) = 10000 := by decide
