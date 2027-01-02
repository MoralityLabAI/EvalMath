/- UGCS-ENV-688 ulrick_bl_object_detection_vl: ## Score definition exact arithmetic Episode reward = 0.2*reward_parseable + 0.8*reward_geometry_smooth_hungar (binary weight channel per analysis); episode reward bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
