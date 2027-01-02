/- UGCS-ENV-195 abzo/clevr-cogent-traina-r1: weights [1.0 correct,0.2 format] Clevr lines81-107;
   correct symbolic parse/verify >0 ->1 else string fallback <answer> tag extract eq ->1 else0 binary;
   format ThinkParser follows_format binary average single message. reward=1.0*correct+0.2*format bp. -/
def correct_bp (symOk strEq : Bool) : Int := if symOk || strEq then 10000 else 0
example : correct_bp true false = 10000 := by decide
example : correct_bp false true = 10000 := by decide
example : correct_bp false false = 0 := by decide
def follows_bp (ok : Bool) : Int := if ok then 10000 else 0
example : follows_bp true = 10000 := by decide
def reward_bp (c f : Int) : Int := c + (2000 * f) / 10000
example : reward_bp 10000 10000 = 12000 := by decide
example : reward_bp 0 10000 = 2000 := by decide
