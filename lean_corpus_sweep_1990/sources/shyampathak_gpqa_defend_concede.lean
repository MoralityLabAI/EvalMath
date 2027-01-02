/- UGCS-ENV-345 shyampathak_gpqa_defend_concede: ## Score definition exact arithmetic  self_assessment: verdict None ->0.0 unclear; was_correct ->1.0 iff verdict=='defend' else 0.0; wrong ->1.0 iff v (sole weight1 binary channel per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
