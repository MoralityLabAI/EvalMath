/- UGCS-ENV-2259 vv_4wall_browser_miniwob: clamp wrapper staged min1 max0 formula cited kernel slow examples omitted. -/
def clamp01_float (x : Float) : Float := if x < 0.0 then 0.0 else if x > 1.0 then 1.0 else x
