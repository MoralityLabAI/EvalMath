/- UGCS-ENV-6 abhinav0231/opssmith-eg: reward verified_pass weight 1.0 binary exit_code==0 ->1.0 else 0.0 (taskset.py);
   default dense_evidence_weight=0.0 pure binary; dense branch only failed trajectories dense=w*coverage*(1-0.5*guess_rate) capped 0.95 round4.
   Values x10000 basis points. -/
def pass_bp (exit0 : Bool) : Int := if exit0 then 10000 else 0
example : pass_bp true = 10000 := by decide
example : pass_bp false = 0 := by decide
def dense_bp (w cov g : Int) : Int :=
  let inner := 10000 - g / 2;
  let d := w * cov * inner / 10000 / 10000;
  let d2 := if d > 9500 then 9500 else if d < 0 then 0 else d;
  d2
example : dense_bp 0 8000 2000 = 0 := by decide
example : dense_bp 5000 8000 2000 = 3600 := by decide
