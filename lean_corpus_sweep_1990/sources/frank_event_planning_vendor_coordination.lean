/- UGCS-ENV-9 frank/event-planning-vendor-coordination: rubric weighted sum, kernel-checked Lean 4.35.0 -/
def wStruc : Float := 0.20
def wAct : Float := 0.25
def wDom : Float := 0.25
def wComm : Float := 0.15
def wComp : Float := 0.15
-- episode score = sum of five capped funcs with these weights (source __init__.py lines 743-751)
def episode (s a d c m : Float) : Float := wStruc*s + wAct*a + wDom*d + wComm*c + wComp*m
example : wStruc + wAct + wDom + wComm + wComp = 1.0 := by decide
example : episode 1.0 1.0 1.0 1.0 1.0 = 1.0 := by decide
example : episode 0.0 0.0 0.0 0.0 0.0 = 0.0 := by decide
-- check_structure_quality component caps: min(secs/8,1)*0.3 + min(hdrs/5,1)*0.25 + min(wc/400,1)*0.25 + min(spec/6,1)*0.2 capped 1.0
def struc (secs hdrs wc spec : Float) : Float :=
  min (secs/8.0) 1.0 * 0.3 + min (hdrs/5.0) 1.0 * 0.25 + min (wc/400.0) 1.0 * 0.25 + min (spec/6.0) 1.0 * 0.2
example : struc 8 5 400 6 = 1.0 := by decide
example : struc 0 0 0 0 = 0.0 := by decide
example : struc 16 10 800 12 = 1.0 := by decide
