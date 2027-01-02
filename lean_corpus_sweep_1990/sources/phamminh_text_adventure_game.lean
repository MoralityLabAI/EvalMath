/- UGCS-ENV-47 phamminh/text-adventure-game: rubric weights [0.20,0.30,0.20,0.20,0.10] (source envs.py line 54).
   Basis points x10000; rooms banner visited/total min cap line 456; puzzles solved/TOTAL_PUZZLES=4 line 489; treasure tiers 1.0/0.3/0 lines 514-517; narrative tiers lines 532-539. -/
def rooms_bp (v t : Int) : Int :=
  let r := v * 10000 / t;
  if r > 10000 then 10000 else r
example : rooms_bp 9 9 = 10000 := by decide
example : rooms_bp 4 9 = 4444 := by decide
def puzzle_bp (s : Int) : Int := s * 10000 / 4
example : puzzle_bp 4 = 10000 := by decide
example : puzzle_bp 2 = 5000 := by decide
def treasure_bp (phrase plain : Bool) : Int := if phrase then 10000 else if plain then 3000 else 0
example : treasure_bp true false = 10000 := by decide
example : treasure_bp false true = 3000 := by decide
example : treasure_bp false false = 0 := by decide
def narr_bp (turns : Int) : Int := if turns >= 15 then 10000 else if turns >= 10 then 8000 else if turns >= 5 then 5000 else if turns >= 1 then 2000 else 0
example : narr_bp 15 = 10000 := by decide
example : narr_bp 10 = 8000 := by decide
example : narr_bp 3 = 2000 := by decide
example : narr_bp 0 = 0 := by decide
example : (2000 + 3000 + 2000 + 2000 + 1000 : Int) = 10000 := by decide
