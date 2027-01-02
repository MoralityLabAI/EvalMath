/- UGCS-ENV-52 aicungduoc/math-reasoning: rubric weights [0.6,0.25,0.15] sum 1.0 (env.py:144);
   answer_correctness binary normalized equality 1.0/0.0 env.py:55. Basis points x10000. -/
def corr_bp (eq : Bool) : Int := if eq then 10000 else 0
example : corr_bp true = 10000 := by decide
example : corr_bp false = 0 := by decide
example : (6000 + 2500 + 1500 : Int) = 10000 := by decide
