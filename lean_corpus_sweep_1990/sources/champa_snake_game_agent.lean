/- UGCS-ENV-46 champa/snake-game-agent: rubric weights [0.3,0.35,0.15,0.1,0.1] (source snake_game_agent/__init__.py line 360).
   Basis points x10000; validity valid/total line 246; food min(collected/total) line 266; survival valid/max cap line 286; efficiency valid/total line 121. -/
def frac_bp (a b : Int) : Int := if b > 0 then a * 10000 / b else 0
example : frac_bp 3 4 = 7500 := by decide
example : frac_bp 0 4 = 0 := by decide
def survival_bp (valid mx : Int) : Int :=
  let r := valid * 10000 / mx;
  if r > 10000 then 10000 else r
example : survival_bp 15 30 = 5000 := by decide
example : survival_bp 30 30 = 10000 := by decide
example : (3000 + 3500 + 1500 + 1000 + 1000 : Int) = 10000 := by decide
