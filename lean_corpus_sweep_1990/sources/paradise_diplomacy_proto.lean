/- UGCS-ENV-171 paradise/diplomacy-proto: sole channel diplomacy_reward weight 1.0 (proto_env.py:34 funcs/weights);
   text = lowercase join of all completion message contents; base 0.5; cooperative keywords 10 x +0.1 membership once; hostile 5 x -0.15; strategic 5 x +0.05;
   clamp max(0.0,min(1.0,score)) asymmetric proto_env.py:18-32. Basis points x10000 Int counts membership booleans. -/
def diplomacy_bp (coop hostile strat : Int) : Int :=
  let raw := 5000 + coop * 1000 - hostile * 1500 + strat * 500;
  if raw > 10000 then 10000 else if raw < 0 then 0 else raw
example : diplomacy_bp 0 0 0 = 5000 := by decide
example : diplomacy_bp 10 0 5 = 10000 := by decide
example : diplomacy_bp 0 5 0 = 0 := by decide
example : diplomacy_bp 3 1 2 = 7500 := by decide
def reward_bp (c h s : Int) : Int := diplomacy_bp c h s
example : reward_bp 1 0 1 = 6500 := by decide
