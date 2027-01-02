/- UGCS-ENV-50 konstantinbelenko/slopcodebench-v1: reward strict_pass_rate weight 1.0 from verifier reward.json signals (taskset.py @vf.reward);
   solved metric 1.0 iff strict==1.0. Per-task test.sh signal formulas not inspectable offline (Harbor dataset) - cited, not formalized here. -/
def solved_bp (strictEq1 : Bool) : Int := if strictEq1 then 10000 else 0
example : solved_bp true = 10000 := by decide
example : solved_bp false = 0 := by decide
def step_score_bp (ok : Bool) : Int := if ok then 10000 else 0
example : step_score_bp true = 10000 := by decide
example : step_score_bp false = 0 := by decide
