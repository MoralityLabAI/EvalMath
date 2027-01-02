/- UGCS-ENV-18 cosmonaut/app-pot-code-eval: rubric weights [1.0,0.3] UNNORMALIZED sum 1.3 (source app_pot_code_eval.py weights=[1.0,0.3]).
   Basis points x10000; correctness binary 1.0/0.0; compilation 1.0 except SyntaxError 0.0. -/
def correctness (ok : Bool) : Int := if ok then 10000 else 0
def compiles (ok : Bool) : Int := if ok then 10000 else 0
def episode_bp (c k : Bool) : Int := correctness c + compiles k * 3 / 10
example : episode_bp true true = 13000 := by decide
example : episode_bp true false = 10000 := by decide
example : episode_bp false true = 3000 := by decide
example : episode_bp false false = 0 := by decide
