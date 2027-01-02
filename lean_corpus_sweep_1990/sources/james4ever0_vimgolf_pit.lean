/- UGCS-ENV-169 james4ever0/vimgolf-pit: sole reward channel correct_answer_reward_func weight 1.0 (vimgolf_pit.py:108);
   reward = 1.0 * correct binary {0,1}: solution = first non-empty line after vimgolf.vimgolf.format_ of completion[-1] content (vimgolf_pit.py:93-94,73-79);
   empty/None solution -> falsy -> validated stays False -> 0.0 without verifier call (vimgolf_pit.py:120-122);
   non-empty -> env.verify_keys(solution) bool -> 1.0 if correct else 0.0 (vimgolf_pit.py:105-106,114-122).
   Basis points x10000 Int; verify_keys external vimgolf-gym==0.1.1 opaque. -/
def vimgolf_bp (sol : String) (verify : Bool) : Int :=
  if sol == "" then 0 else if verify then 10000 else 0
example : vimgolf_bp "" true = 0 := by decide
example : vimgolf_bp "iHi<Esc>:wq" true = 10000 := by decide
example : vimgolf_bp "iHi<Esc>:wq" false = 0 := by decide
def reward_bp (sol : String) (verify : Bool) : Int := vimgolf_bp sol verify
example : reward_bp "" false = 0 := by decide
