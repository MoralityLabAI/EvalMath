/- UGCS-ENV-196 adi-kmt/nyt-connections: rubric weights [success1.0 efficiency0.3 progress0.2 format0.1] sum1.6;
   success 1 if found_groups==4 else0; efficiency (4-mistakes)/4 = lives/4 if found else0; progress found/4 continuous; format avg parser parse-success over assistant messages.
   Basis points x10000 Int. -/
def success_bp (found4 : Bool) : Int := if found4 then 10000 else 0
def eff_bp (found4 : Bool) (lives : Int) : Int := if !found4 then 0 else lives * 2500
example : eff_bp true 4 = 10000 := by decide
example : eff_bp true 2 = 5000 := by decide
example : eff_bp false 4 = 0 := by decide
def prog_bp (found : Int) : Int := found * 2500
example : prog_bp 4 = 10000 := by decide
example : prog_bp 1 = 2500 := by decide
def fmt_bp (sumOk msgs : Int) : Int := if msgs <= 0 then 0 else (sumOk * 10000) / msgs
example : fmt_bp 2 2 = 10000 := by decide
example : fmt_bp 1 2 = 5000 := by decide
def reward_bp (s e p f : Int) : Int := s + (3000 * e) / 10000 + (2000 * p) / 10000 + (1000 * f) / 10000
example : reward_bp 10000 10000 10000 10000 = 16000 := by decide
example : reward_bp 0 0 2500 0 = 500 := by decide
