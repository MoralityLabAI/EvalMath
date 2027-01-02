/- UGCS-ENV-1327 chase_brower_colorfill: mean eight channel credits 1/(1+diff) white special omitted staged approximation eight credits kernel slow examples omitted. -/
def cf_credits_float (ds : List Float) : Float := let inv := ds.map (fun d => 1.0/(1.0+d)); (inv.foldl (fun acc x => acc + x) 0.0) / 8.0
