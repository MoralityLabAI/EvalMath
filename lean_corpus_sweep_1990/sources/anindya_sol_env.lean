/- UGCS-ENV-1085 anindya/sol-env: solubility_improvement compute_esol(current)-initial_log_s continuous unbounded weight1 invalid mol -1.0 external opaque; wrapper Float staged kernel slow examples omitted. -/
def sol_float (diff : Float) (invalid : Bool) : Float := if invalid then -1.0 else diff
