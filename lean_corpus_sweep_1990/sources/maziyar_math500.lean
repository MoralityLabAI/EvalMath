/- UGCS-ENV-1757 maziyar/math500: weights [thinking0.2 format0.2 correct1.0] funcs order; R=0.2*thinking+0.2*format+1.0*correct bool channels sum1.4 max14000bp.
   Basis points x10000 Int bools contributions2000/2000/10000. -/
def m_bp (th fmt cor : Bool) : Int :=
 (if th then 2000 else 0)+(if fmt then 2000 else 0)+(if cor then 10000 else 0)
example : m_bp true true true = 14000 := by decide
example : m_bp false false true = 10000 := by decide
example : m_bp true false false = 2000 := by decide
example : m_bp false false false = 0 := by decide
def reward_bp (t f c:Bool) : Int := m_bp t f c
example : reward_bp true true false = 4000 := by decide
