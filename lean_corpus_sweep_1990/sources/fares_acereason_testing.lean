/- UGCS-ENV-168 fares/acereason-testing: sole reward channel MathRubric.correct_answer weight 1.0 (acereason_testing.py:26; math_rubric.py:74 default weight rubric.py:68-70);
   reward = 1.0 * correct_answer binary {0,1}: response = parser.parse_answer(completion) (Parser(extract_boxed_answer) default use_think=False acereason_testing.py:25;
   ThinkParser gates </think> when use_think=True), len>50000 chars -> 0.0 math_rubric.py:93-98, empty response -> 0.0 math_rubric.py:31-33,
   math_verify parse(\\boxed{answer}) vs parse(\\boxed{response}) verify equality -> float(is_correct) math_rubric.py:39-48, exceptions/timeout>5s/hard 120s -> 0.0 math_rubric.py:49-51,106-136.
   Basis points x10000 Int; equality channel opaque bool ok. -/
def verify_bp (ok : Bool) : Int := if ok then 10000 else 0
example : verify_bp true = 10000 := by decide
example : verify_bp false = 0 := by decide
def response_ok_bp (resp : String) (chars : Int) : Int :=
  if chars > 50000 then 0 else if resp == "" then 0 else 10000
example : response_ok_bp "" 10 = 0 := by decide
example : response_ok_bp "x" 60000 = 0 := by decide
example : response_ok_bp "x" 10 = 10000 := by decide
def reward_bp (ok : Bool) : Int := verify_bp ok
example : reward_bp true = 10000 := by decide
