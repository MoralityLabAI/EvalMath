/- UGCS-ENV-205 anakin87/tictactoe: weights [win1.0 format0.2 invalid_penalty1.0]; win winner X1 draw0.5 None/O0;
   format ThinkParser? binary; invalid penalty -0.1 flat weight1 contribution -1000bp; sum no clamp. Basis points x10000 Int. -/
def ttt_bp (winbp : Int) (fmtOk invalid : Bool) : Int := winbp + (2000 * (if fmtOk then 10000 else 0)) / 10000 + (if invalid then -1000 else 0)
example : ttt_bp 10000 true false = 12000 := by decide
example : ttt_bp 5000 true false = 7000 := by decide
example : ttt_bp 10000 true true = 11000 := by decide
example : ttt_bp 0 false true = -1000 := by decide
def reward_bp (w : Int) (f i : Bool) : Int := ttt_bp w f i
example : reward_bp 5000 false true = 4000 := by decide
