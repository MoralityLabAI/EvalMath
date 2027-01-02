/- UGCS-ENV-1470 fang_tech_stack_decisions_buyapi: count-over-total ratio wrapper staged formula cited kernel slow examples omitted. -/
def ratio_float (cnt tot : Float) : Float := if tot <= 0.0 then 0.0 else cnt / tot
