/- UGCS-ENV-172 sboesen/aime2025: sole reward channel MathRubric.correct_answer weight 1.0 (aime2025.py:19; math_rubric.py:74 default weight rubric.py:68-70);
   reward = 1.0 * correct_answer binary; dataset opencompass/AIME2025 I+II test concatenated preprocessed answer=strip_non_numeric digits and '.' data_utils.py:281-290,131-138,111-113;
   response parse/extract boxed same wrapper as fares UGCS-ENV-168: len>50000->0, empty->0, math_verify equality bool, exceptions/timeouts->0 math_rubric.py:31-51,87-138.
   Basis points x10000 Int. -/
def verify_bp (ok : Bool) : Int := if ok then 10000 else 0
example : verify_bp true = 10000 := by decide
example : verify_bp false = 0 := by decide
def reward_bp (ok : Bool) : Int := verify_bp ok
example : reward_bp true = 10000 := by decide
