/- UGCS-ENV-1491 genime/vf-react-scene-eval: per assistant message parser term -1 no XML/bad/exception else0; return sum(rewards)/len(model_messages) empty0 signed avg bp.
   Basis points x10000 Int sumOk msgs each term -10000/0. -/
def avg_bp (sumTerm msgs : Int) : Int := if msgs <= 0 then 0 else sumTerm / msgs
example : avg_bp (-10000) 1 = -10000 := by decide
example : avg_bp (-20000) 2 = -10000 := by decide
example : avg_bp 0 3 = 0 := by decide
def reward_bp (s m : Int) : Int := avg_bp s m
example : reward_bp (-10000) 1 = -10000 := by decide
