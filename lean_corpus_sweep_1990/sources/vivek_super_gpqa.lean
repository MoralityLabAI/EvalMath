/- UGCS-ENV-174 vivek/super-gpqa: rubric funcs [correct_reward_function, ThinkParser format] weights [1.0,0.5] super_gpqa.py:69-72;
   correct = exact string equality response == answer_letter binary super_gpqa.py:60-66; response = ThinkParser(extract_boxed_answer).parse_answer:
   no </think> -> empty -> 0 unless empty answer; after </think> extract last \\boxed{...} brace-balanced content UNSTRIPPED data_utils.py:97-108, no boxed passthrough != letter -> 0;
   format = ThinkParser.get_format_reward_func binary per assistant message averaged think_parser.py:33-56.
   reward = 1.0*correct + 0.5*format in [0,1.5]; basis points x10000 Int. -/
def correct_bp (r a : String) : Int := if r == a then 10000 else 0
example : correct_bp "A" "A" = 10000 := by decide
example : correct_bp " A " "A" = 0 := by decide
example : correct_bp "" "A" = 0 := by decide
def follows_format_bp (startThink oneThink oneClose afterNonEmpty : Bool) : Int :=
  if startThink && oneThink && oneClose && afterNonEmpty then 10000 else 0
example : follows_format_bp true true true true = 10000 := by decide
def reward_bp (c f : Int) : Int := c + (5000 * f) / 10000
example : reward_bp 10000 10000 = 15000 := by decide
example : reward_bp 0 10000 = 5000 := by decide
example : reward_bp 10000 0 = 10000 := by decide
