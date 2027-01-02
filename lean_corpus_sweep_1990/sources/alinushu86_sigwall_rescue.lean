/- UGCS-ENV alinushu86/sigwall-rescue: reward rescued_fraction = rescued/total rounded 6dp if total else 0.0 (sim.py score);
   value left or stolen scores nothing. Basis points x10000. -/
def resc_bp (r t : Int) : Int := if t = 0 then 0 else r * 10000 / t
example : resc_bp 7500 10000 = 7500 := by decide
example : resc_bp 0 0 = 0 := by decide
example : resc_bp 10000 10000 = 10000 := by decide
