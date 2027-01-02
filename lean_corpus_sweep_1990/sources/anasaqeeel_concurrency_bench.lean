/- UGCS-ENV-63 anasaqeeel/concurrency-bench: reward 0.0 if any P2P test fails/gate; else 0.2 + 0.5*f2p_frac + 0.3*edge_frac in [0.2,1.0].
   Basis points x10000; fracs capped min(1.0,...). -/
def frac_bp (a b : Int) : Int := if b <= 0 then 10000 else let r := a * 10000 / b; if r > 10000 then 10000 else r
example : frac_bp 8 10 = 8000 := by decide
def reward_bp (gateOk : Bool) (f2p e : Int) : Int :=
  if !gateOk then 0
  else let s := 2000 + f2p * 5000 / 10000 + e * 3000 / 10000;
       if s > 10000 then 10000 else s
example : reward_bp true 10000 10000 = 10000 := by decide
example : reward_bp true 8000 5000 = 7500 := by decide
example : reward_bp false 10000 10000 = 0 := by decide
