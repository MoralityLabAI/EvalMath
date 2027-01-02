/- UGCS-ENV-173 tanush/banking-mrm: default recipe deterministic + use_judge=True rubrics [base_rubric, judge] weights flattened
   [0.2 format,0.5 citation,0.2 allowed_only,0.1 length,1.0 llm_judge] vf_mrm_mini/__init__.py:269-278,321-326;
   reward = 0.2*format + 0.5*citation + 0.2*allowed + 0.1*length + 1.0*judge max 2.0 (bp 20000). Basis points x10000 Int per channel. -/
def format_msg_bp (fieldSets expected : Int) (spacing starts ends : Bool) : Int :=
  let r := if fieldSets > 0 then 4000 * fieldSets / expected else 0;
  let s := r + (if spacing then 2000 else 0) + (if starts then 2000 else 0) + (if ends then 2000 else 0);
  if s > 10000 then 10000 else s
example : format_msg_bp 3 3 true true true = 10000 := by decide
example : format_msg_bp 1 3 true false false = 3333 := by decide
def citation_bp (hits reqLen extra : Int) (none : Bool) : Int :=
  if none then 10000 else
  let s := hits * 10000 / (if reqLen <= 0 then 1 else reqLen);
  let s2 := s - 1000 * extra;
  if s2 < 0 then 0 else s2
example : citation_bp 2 2 0 false = 10000 := by decide
example : citation_bp 1 2 0 false = 5000 := by decide
example : citation_bp 2 2 1 false = 9000 := by decide
example : citation_bp 0 2 0 false = 0 := by decide
example : citation_bp 0 0 0 true = 10000 := by decide
def allowed_bp (tagPresent citedNonEmpty subset : Bool) : Int :=
  if !tagPresent then 0 else if !citedNonEmpty then 0 else if subset then 10000 else 0
example : allowed_bp true true true = 10000 := by decide
example : allowed_bp false true true = 0 := by decide
example : allowed_bp true true false = 0 := by decide
def length_bp (words : Int) : Int :=
  if words < 60 then (if (words - 20) * 250 < 0 then 0 else (words - 20) * 250)
  else if words > 220 then ((280 - words) * 10000) / 60
  else 10000
example : length_bp 100 = 10000 := by decide
example : length_bp 40 = 5000 := by decide
example : length_bp 10 = 0 := by decide
example : length_bp 250 = 5000 := by decide
example : length_bp 300 = -3334 := by decide
def judge_bp (yesOnly noOnly hasDigit : Bool) (valbp : Int) : Int :=
  if yesOnly && !noOnly && !hasDigit then 10000
  else if noOnly && !yesOnly && !hasDigit then 0
  else
    let v := if valbp > 10000 then (if valbp <= 100000 then valbp / 10 else 10000) else valbp;
    let v2 := if v < 0 then 0 else v;
    if v2 > 10000 then 10000 else v2
example : judge_bp true false false 0 = 10000 := by decide
example : judge_bp false true false 0 = 0 := by decide
example : judge_bp false false false 8000 = 8000 := by decide
example : judge_bp false false false 95000 = 9500 := by decide
example : judge_bp false false false 200000 = 10000 := by decide
def reward_bp (f c a l j : Int) : Int :=
  (2000 * f) / 10000 + (5000 * c) / 10000 + (2000 * a) / 10000 + (1000 * l) / 10000 + (10000 * j) / 10000
example : reward_bp 10000 10000 10000 10000 10000 = 20000 := by decide
example : reward_bp 0 10000 10000 10000 10000 = 18000 := by decide
