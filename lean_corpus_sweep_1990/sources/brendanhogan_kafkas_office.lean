/- UGCS-ENV-1286 brendanhogan/kafkas-office: permit used max1 ready-start return round(0.9+0.1*min1 fastest/used,4) round4 omitted staged; declared declared_ok1 else0 Float staged kernel slow examples omitted. -/
def permit_float (ready wstart fastest : Float) : Float :=
 let used := if (ready-wstart) < 1.0 then 1.0 else ready-wstart;
 let r := fastest / used;
 let cap := if r > 1.0 then 1.0 else r;
 0.9 + 0.1*cap
def declared_float (ok : Bool) : Float := if ok then 1.0 else 0.0
