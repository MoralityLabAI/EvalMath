/- UGCS-ENV-1268 bhogan94/q-programming-language: q_reward empty whitespace -0.2 floor; fallback0.5 code nonempty; per test passed fraction plus all-or-nothing bonus external execution wrapper Float staged kernel slow examples omitted. -/
def q_float (empty : Bool) (codeNonEmpty : Bool) (passed total : Float) (bonus : Bool) : Float :=
 if empty then -0.2
 else if codeNonEmpty && total <= 0.0 then 0.5
 else
  let rate := if total <= 0.0 then 0.0 else passed / total;
  let r := rate + (if bonus then 1.0 else 0.0);
  r
