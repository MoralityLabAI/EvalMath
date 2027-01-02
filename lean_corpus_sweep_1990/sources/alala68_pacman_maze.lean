/- UGCS-ENV-45 alala68/pacman-maze: rubric weights [0.35,0.25,0.25,0.15] (source pacman_maze/__init__.py line 486).
   Basis points x10000; validity tiers error 0 / cherry 1.0 / valid-nogoal 0.2 line 302; efficiency len(optimal)/len(path) cap line 358; format tags tiers line 453-457. -/
def validity_bp (err cherry : Bool) : Int := if err then 0 else if cherry then 10000 else 2000
example : validity_bp false true = 10000 := by decide
example : validity_bp false false = 2000 := by decide
example : validity_bp true false = 0 := by decide
def eff_bp (opt p : Int) : Int :=
  let r := opt * 10000 / p;
  if r > 10000 then 10000 else r
example : eff_bp 10 10 = 10000 := by decide
example : eff_bp 10 20 = 5000 := by decide
example : eff_bp 5 10 = 5000 := by decide
example : (3500 + 2500 + 2500 + 1500 : Int) = 10000 := by decide
