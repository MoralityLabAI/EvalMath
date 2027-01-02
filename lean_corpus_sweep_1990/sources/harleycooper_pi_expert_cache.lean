/- UGCS-ENV-1512 harleycooper/pi-expert-cache: reuse sum counts label index action over8 frac staged wrapper exact kernel slow examples omitted. -/
def reuse_float (cs : List Float) : Float := cs.foldl (fun acc x => acc + x) 0.0 / 8.0
