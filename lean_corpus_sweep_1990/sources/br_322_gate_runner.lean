/- UGCS-ENV-59 br-322/gate-runner: reward = 0.70*tanh(DSR) -0.20*PBO -0.05*complexity +0.10*validity clipped [-1,1] (tanh Float not kernel-reduced);
   invalid strategy reward 0.0 default; validity 1.0 valid else 0.0; complexity parameter_count/8.0. Basis points x10000 allow negatives clip. -/
def invalid_bp : Int := 0
example : invalid_bp = 0 := by decide
def val_bp (valid : Bool) : Int := if valid then 10000 else 0
example : val_bp true = 10000 := by decide
example : val_bp false = 0 := by decide
def cx_bp (p : Int) : Int := p * 10000 / 8
example : cx_bp 8 = 10000 := by decide
example : cx_bp 4 = 5000 := by decide
example : (7000 + 2000 + 500 + 1000 : Int) = 10500 := by decide
