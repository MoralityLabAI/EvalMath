/- UGCS-ENV-179 adit/qrcode-parse: channels [_exact_match weight1.0, _lenient_match weight0.0] -> scored exact only;
   r=1.0 iff stripped concatenated completion text == stripped answer exactly else0.0; lenient alnum-boundary substring weight0 contributes0.
   Basis points x10000 Int bool eq. -/
def exact_bp (eq : Bool) : Int := if eq then 10000 else 0
example : exact_bp true = 10000 := by decide
example : exact_bp false = 0 := by decide
def reward_bp (eq : Bool) : Int := exact_bp eq
example : reward_bp true = 10000 := by decide
