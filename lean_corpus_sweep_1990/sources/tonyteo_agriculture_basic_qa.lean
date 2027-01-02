/- UGCS-ENV-2180 tonyteo/agriculture-basic-qa: keyword frac found/len none keywords0.5 staged edge bool; found over len frac bp none keywords edge staged kernel slow examples omitted.
   Basis points x10000 Int found total noneEdge. -/
def kw_bp (found total : Int) (noneEdge : Bool) : Int := if noneEdge then 5000 else if total<=0 then 0 else (found*10000)/total
example : kw_bp 5 10 false = 5000 := by decide
example : kw_bp 10 10 false = 10000 := by decide
example : kw_bp 0 0 true = 5000 := by decide
def reward_bp (f t:Int) (ne:Bool) : Int := kw_bp f t ne
example : reward_bp 1 2 false = 5000 := by decide
