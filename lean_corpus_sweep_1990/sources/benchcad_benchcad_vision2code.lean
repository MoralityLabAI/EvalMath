/- UGCS-ENV-1263 benchcad/benchcad-vision2code: iou_reward weight1 code empty0 exec raise0 else iou external execution opaque wrapper Float staged kernel slow examples omitted. -/
def iou_float (empty execErr : Bool) (iou : Float) : Float := if empty || execErr then 0.0 else iou
