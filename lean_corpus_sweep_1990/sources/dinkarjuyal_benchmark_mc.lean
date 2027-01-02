/- UGCS-ENV-186 dinkarjuyal/benchmark-mc: default branch _score_answer completion[-1] content strip; last non-empty line upper;
   re.search \\b([A-D])\\b first standalone letter on last line decides return 1.0 if letter==answer.upper() else0.0 immediately.
   Basis points x10000 Int bool letterMatch. -/
def mc_bp (letterMatch : Bool) : Int := if letterMatch then 10000 else 0
example : mc_bp true = 10000 := by decide
example : mc_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := mc_bp b
example : reward_bp false = 0 := by decide
