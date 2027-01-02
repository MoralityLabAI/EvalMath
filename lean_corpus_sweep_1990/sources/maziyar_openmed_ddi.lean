/- UGCS-ENV-1765 maziyar/openmed-ddi: weights [accuracy0.8 thinking0.15 boxed0.05];
   accuracy binary exact letter fail-closed; thinking discrete tiers {1,.5,.25,.3,.2,0} bp; boxed {1,.8,0} bp; weighted sum max10000 bp. -/
def ddi_bp (acc : Bool) (thinkbp boxbp : Int) : Int :=
 (if acc then 8000 else 0) + (1500 * thinkbp) / 10000 + (500 * boxbp) / 10000
example : ddi_bp true 10000 10000 = 10000 := by decide
example : ddi_bp true 5000 8000 = 9150 := by decide
example : ddi_bp false 10000 0 = 1500 := by decide
def reward_bp (a:Bool) (t b:Int) : Int := ddi_bp a t b
example : reward_bp true 2500 0 = 8375 := by decide
