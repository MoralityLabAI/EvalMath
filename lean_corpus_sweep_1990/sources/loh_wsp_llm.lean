/- UGCS-ENV-1720 loh/wsp-llm: loh/wsp-llm: part sick healthy fixed min1 max0 (fixed-sick)/(healthy-sick) clipped Float formula staged kernel reduction slow offline examples omitted. -/
def part_float (sick healthy fixed : Float) : Float :=
 let r := (fixed-sick)/(healthy-sick);
 if r<0.0 then 0.0 else if r>1.0 then 1.0 else r
