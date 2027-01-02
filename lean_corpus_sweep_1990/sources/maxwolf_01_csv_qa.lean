/- UGCS-ENV-170 maxwolf-01/csv-qa: sole reward func reward_exact_numeric_match weight 1.0 (csv_qa.py:148-150,231-233) wrapped RubricGroup parser XMLParser answer_field answer (csv_qa.py:153);
   guess = XMLParser.parse_answer last answer-bearing assistant message <answer> content stripped; reward = 1.0 if guess == answer else 0.0 exact string equality, binary;
   ToolMonitorRubric metrics total_tool_calls/csv_filter_calls/csv_agg_calls weight 0.0 contribute 0 (tool_env.py:30-47; rubric.py:72-74);
   EnvGroup routes reward = child env reward exactly env_group.py:109,117. Basis points x10000 Int. -/
def exact_bp (g a : String) : Int := if g == a then 10000 else 0
example : exact_bp "29.98" "29.98" = 10000 := by decide
example : exact_bp "29.9" "29.98" = 0 := by decide
example : exact_bp "[\"Widget D\", \"Widget A\"]" "[\"Widget D\", \"Widget A\"]" = 10000 := by decide
def metric_bp : Int := 0
example : metric_bp = 0 := by decide
def reward_bp (g a : String) : Int := exact_bp g a
example : reward_bp "29.98" "29.98" = 10000 := by decide
