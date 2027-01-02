/- UGCS-ENV-198 aevion/aevion-chess-mate: reward_mate return1.0 if ход in допустимые else0.0 set membership normalized solutions; empty completion0.0 binary.
   Basis points x10000 Int bool inSet notEmpty. -/
def mate_bp (notEmpty inSet : Bool) : Int := if !notEmpty then 0 else if inSet then 10000 else 0
example : mate_bp true true = 10000 := by decide
example : mate_bp true false = 0 := by decide
example : mate_bp false true = 0 := by decide
def reward_bp (n i : Bool) : Int := mate_bp n i
example : reward_bp false false = 0 := by decide
