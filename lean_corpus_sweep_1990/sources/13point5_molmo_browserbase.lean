/- UGCS-ENV-176 13point5/molmo-browserbase: sole reward judge_task_completion weight 1.0 binary LLM judge;
   return 1.0 if judge_response.strip().lower().startswith("yes") else 0.0; fail-closed any other output 0.0 (analysis molmo_browserbase.py cited).
   Basis points x10000 Int bool startsWithYes. -/
def judge_bp (startsWithYes : Bool) : Int := if startsWithYes then 10000 else 0
example : judge_bp true = 10000 := by decide
example : judge_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := judge_bp b
example : reward_bp false = 0 := by decide
