/- UGCS-ENV-2 aravind-k/durable-notebook naive grader: per question mean of per-slot booleans (present non-empty, never ground truth);
   overall mean over questions sum/len if nonempty else 0.0. Basis points x10000. -/
def slotq_bp (passes n : Int) : Int := if n = 0 then 0 else passes * 10000 / n
example : slotq_bp 3 4 = 7500 := by decide
example : slotq_bp 0 0 = 0 := by decide
def overall_bp (qs : Int) (n : Int) : Int := if n = 0 then 0 else qs / n
example : overall_bp 75000 10 = 7500 := by decide
example : overall_bp 0 0 = 0 := by decide
