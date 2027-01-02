/- UGCS-ENV-185 cognida/ar-credit-release-v1: channels decision_accuracy0.55 reason_code0.25 conditions0.10 submitted_decision_format0.10 sum1.0 binary;
   submitted_once_metric add_metric weight0.0 contributes0. Composite weighted sum bp bool channels. -/
def comp_bp (d r c f : Int) : Int := (5500 * d) / 10000 + (2500 * r) / 10000 + (1000 * c) / 10000 + (1000 * f) / 10000
example : comp_bp 10000 10000 10000 10000 = 10000 := by decide
example : comp_bp 10000 0 0 0 = 5500 := by decide
example : comp_bp 0 10000 0 0 = 2500 := by decide
def bin_bp (eq : Bool) : Int := if eq then 10000 else 0
example : bin_bp true = 10000 := by decide
