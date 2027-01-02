/- UGCS-ENV-2149 tarive_gpu_rightsizing_v1: count-over-total ratio wrapper staged formula cited kernel slow examples omitted. -/
def ratio_float (cnt tot : Float) : Float := if tot <= 0.0 then 0.0 else cnt / tot
