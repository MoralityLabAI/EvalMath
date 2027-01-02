/- UGCS-ENV-1246 aurelian/calibrated-forecasting: aurelian/calibrated-forecasting: reward 1-(p-answer)^2 exactly unparseable0 market_skill abs(p-0.5)*2 cited Float staged kernel slow examples omitted. -/
def cf_float (p ans : Float) (unparseable : Bool) : Float :=
 if unparseable then 0.0 else 1.0 - (p-ans)*(p-ans)
def ms_float (p : Float) : Float := (if p-0.5 < 0.0 then -(p-0.5) else p-0.5) * 2.0
