/- UGCS-ENV-244 aliceisjustplaying_elegiac_couplets: ## Score definition exact arithmetic Positive terms weighted sum format*0.35 minlen*0.12 gated format length*0.08 meter*0.30 topic*0.10 syntax*0.05; p (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
