/- UGCS-ENV-167 dan/simple-algebra: rubric weights [1.0,0.2] over [correct_answer, ThinkParser format] (simple_algebra.py:23-26);
   correct_answer = exact string equality of stripped parsed last-assistant content vs dataset answer stripped, binary {0,1} simple_algebra.py:5-8 (Python .strip() both sides);
   format channel = ThinkParser.get_format_reward_func: follows_format binary per assistant message averaged over messages, single turn => {0,1} think_parser.py:33-56
   (startswith <think>, exactly one <think> and one </think>, non-empty after </think>).
   reward = 1.0*correct + 0.2*format in [0,1.2]; basis points x10000 Int. -/
def follows_format_bp (startThink oneThink oneClose afterNonEmpty : Bool) : Int :=
  if startThink && oneThink && oneClose && afterNonEmpty then 10000 else 0
example : follows_format_bp true true true true = 10000 := by decide
example : follows_format_bp false true true true = 0 := by decide
example : follows_format_bp true false true true = 0 := by decide
def correct_bp (r a : String) : Int := if r == a then 10000 else 0
example : correct_bp "42" "42" = 10000 := by decide
example : correct_bp "43" "42" = 0 := by decide
def reward_bp (c f : Int) : Int := c + (2000 * f) / 10000
example : reward_bp 10000 10000 = 12000 := by decide
example : reward_bp 0 10000 = 2000 := by decide
example : reward_bp 10000 0 = 10000 := by decide
