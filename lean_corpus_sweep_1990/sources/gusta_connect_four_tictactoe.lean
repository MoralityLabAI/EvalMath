/- UGCS-ENV-44 gusta/connect-four-tictactoe: rubric weights [0.35,0.30,0.20,0.15] (source connect_four_tictactoe/__init__.py line 716).
   Basis points x10000; optimal tiers matches>=len*0.5 ->1.0 elif >0 ->0.5 else 0 lines 551-555; format lines<=5 1.0 <=10 0.7 else 0.4 lines 575-579. -/
def optimal_bp (m k : Int) : Int :=
  if m * 2 >= k then 10000 else if m > 0 then 5000 else 0
example : optimal_bp 2 4 = 10000 := by decide
example : optimal_bp 1 4 = 5000 := by decide
example : optimal_bp 0 4 = 0 := by decide
def fmt_bp (lines : Int) : Int := if lines <= 5 then 10000 else if lines <= 10 then 7000 else 4000
example : fmt_bp 5 = 10000 := by decide
example : fmt_bp 10 = 7000 := by decide
example : fmt_bp 11 = 4000 := by decide
example : (3500 + 3000 + 2000 + 1500 : Int) = 10000 := by decide
