/- UGCS-ENV-19 crytal/network-topology-routing-sim: rubric weights [0.25,0.30,0.20,0.15,0.10] (source __init__.py line 473).
   Basis points x10000; routing_correctness = 2000 format + 2000 trace + 3000*(found/total) + 500 per dest, cap min(1.0) line 288. -/
def routing_bp (fmt tr : Bool) (found total ndest : Int) : Int :=
  let base := (if fmt then 2000 else 0) + (if tr then 2000 else 0)
  let frac := if total > 0 then 3000 * found / total else 0
  let dests := ndest * 500
  let s := base + frac + dests
  if s > 10000 then 10000 else s
example : routing_bp true true 4 4 4 = 9000 := by decide
example : routing_bp true true 2 4 0 = 5500 := by decide
example : routing_bp false false 0 4 0 = 0 := by decide
example : routing_bp true true 8 4 8 = 10000 := by decide
example : (2500 + 3000 + 2000 + 1500 + 1000 : Int) = 10000 := by decide
