/- UGCS-ENV-1546 hyperpotatoneo/llm-sudoku: reward count_correct_predictions/len blank cells frac exact Int bp weight1.
   Basis points x10000 Int correct blank. -/
def sud_bp (correct blank : Int) : Int := if blank <= 0 then 0 else (correct*10000)/blank
example : sud_bp 5 10 = 5000 := by decide
example : sud_bp 10 10 = 10000 := by decide
example : sud_bp 0 10 = 0 := by decide
def reward_bp (c b : Int) : Int := sud_bp c b
example : reward_bp 1 4 = 2500 := by decide
