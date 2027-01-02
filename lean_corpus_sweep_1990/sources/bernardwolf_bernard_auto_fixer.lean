/- UGCS-ENV-1265 bernardwolf/bernard-auto-fixer: score strategy exact +0.4 hyphen substring partial +0.2 resolution keyword coverage expected&proposed/expected*0.4 actionability +0.2 any action word return min(score,1) staged Float kernel slow examples omitted. -/
def baf_float (exact partialBool : Bool) (inter expw : Float) (action : Bool) : Float :=
 let s1 := if exact then 0.4 else if partialBool then 0.2 else 0.0;
 let cov := if expw <= 0.0 then 0.0 else (inter / expw) * 0.4;
 let s := s1 + cov + (if action then 0.2 else 0.0);
 if s > 1.0 then 1.0 else s
