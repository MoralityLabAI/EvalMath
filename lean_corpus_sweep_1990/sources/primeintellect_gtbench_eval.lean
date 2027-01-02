/- UGCS-ENV-416 primeintellect_gtbench_eval: ## Score definition exact arithmetic - match_metrics(result, model_seat_idx) -> components dict + composite: `composite = sum(comp (channel binary weight1 per analysis); episode reward exactly bool ok.
   Basis points x10000 Int bool. -/
def c_bp (ok : Bool) : Int := if ok then 10000 else 0
example : c_bp true = 10000 := by decide
example : c_bp false = 0 := by decide
def reward_bp (b : Bool) : Int := c_bp b
example : reward_bp false = 0 := by decide
