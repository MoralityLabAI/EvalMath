/- UGCS-ENV-2244 vibrantlabsai_tau2_infinity_wg: count-over-total ratio wrapper staged formula cited kernel slow examples omitted. -/
def ratio_float (cnt tot : Float) : Float := if tot <= 0.0 then 0.0 else cnt / tot
