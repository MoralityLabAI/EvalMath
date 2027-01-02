/- UGCS-ENV-1226 apokryphosx/chess-eval: reward float(sum(rewards)) per agent move plus illegal -1 wrapper Float staged per-step rules quoted external kernel slow examples omitted. -/
def sum_rewards_float (rs : List Float) : Float := rs.foldl (fun acc r => acc + r) 0.0
def reward_float (rs : List Float) (illegal : Bool) : Float :=
 let s := sum_rewards_float rs;
 if illegal then s - 1.0 else s
