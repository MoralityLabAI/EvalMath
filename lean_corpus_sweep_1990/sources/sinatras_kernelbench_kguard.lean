/- UGCS-ENV-2062 sinatras/kernelbench-kguard: score correctness*(speedup_over_eager+speedup_over_compiled)/2 exact Float staged kernel slow examples omitted. -/
def kb_float (corr s1 s2 : Float) : Float := corr * (s1 + s2) / 2.0
