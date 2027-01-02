/- UGCS-ENV-1543 hunterbown_recursive_coding: count-over-total ratio wrapper staged formula cited kernel slow examples omitted. -/
def ratio_float (cnt tot : Float) : Float := if tot <= 0.0 then 0.0 else cnt / tot
