/- UGCS-ENV-1629 jmedina9/triton-codebase-search: weights judge0.8 efficiency0.2; judge float clipped max0 min1 exception0 bp input opaque;
   efficiency bash_commands==0 0 else max0 1-commands/10 bp; weighted sum exact Int floors. -/
def eff2_bp (cmds : Int) : Int :=
 if cmds==0 then 0 else let r := 10000 - cmds*1000; if r<0 then 0 else r
example : eff2_bp 1 = 9000 := by decide
example : eff2_bp 5 = 5000 := by decide
example : eff2_bp 10 = 0 := by decide
example : eff2_bp 0 = 0 := by decide
def reward_bp (jbp : Int) (cmds : Int) (exc : Bool) : Int :=
 let j := if exc then 0 else (if jbp<0 then 0 else if jbp>10000 then 10000 else jbp);
 let e := (2000 * eff2_bp cmds)/10000;
 (8000 * j)/10000 + e
example : reward_bp 10000 1 false = 9800 := by decide
example : reward_bp 5000 5 false = 5000 := by decide
example : reward_bp 0 10 true = 0 := by decide
