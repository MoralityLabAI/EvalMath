/- UGCS-ENV-2009 ronaldnetawat/pacman: weights win1 final_score0.4 survival0.1 format0.1 sum1.6 max16000bp;
   win bool; final min(score/2500,1) bp score*4 clamp; survival min(steps/300,1) bp steps*100/3 clamp; format XML parser bool; gameNone0.
   Basis points x10000 Int floors. -/
def fs_bp (score : Int) : Int := let r := score*4; if r>10000 then 10000 else r
example : fs_bp 2500 = 10000 := by decide
example : fs_bp 1250 = 5000 := by decide
def sv_bp (steps : Int) : Int := let r := (steps*100)/3; if r>10000 then 10000 else r
example : sv_bp 300 = 10000 := by decide
example : sv_bp 150 = 5000 := by decide
def reward_bp (win : Bool) (score steps : Int) (f : Bool) (gameNone : Bool) : Int :=
 if gameNone then 0 else
 let w := if win then 10000 else 0;
 let fs := (4000 * fs_bp score)/10000;
 let sv := (1000 * sv_bp steps)/10000;
 let fm := (1000 * (if f then 10000 else 0))/10000;
 w+fs+sv+fm
example : reward_bp true 2500 300 true false = 16000 := by decide
example : reward_bp false 0 0 false false = 0 := by decide
example : reward_bp true 1250 150 true false = 10000+2000+500+1000 := by decide
