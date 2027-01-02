/- UGCS-ENV-1289 brendanhogan/sandpile-garden-of-eden: exact wrong_all0 reward1 else round max0 min0.80 0.80*hid_acc-0.10*vis_wrong 4 Float staged kernel slow examples omitted. -/
def sp_reward_float (exact : Bool) (hidacc viswrong : Float) : Float :=
 if exact then 1.0
 else
  let r := 0.80*hidacc - 0.10*viswrong;
  let c := if r<0.0 then 0.0 else if r>0.80 then 0.80 else r;
  c
